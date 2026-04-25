#!/bin/bash
# vidpush — dispatch a vidcreate.py run to the fastest available laptop.
#
# What it does:
#   1. Picks the laptop with most free RAM (priority: 201 > 202 > 200) that
#      isn't already running a vidpush job and has load < 2.0 + ≥3 GiB free.
#   2. Pauses Gradgrind on that laptop (current items finish, then idle).
#   3. Rsyncs /opt/vidcreate code + input_videos to the host (incremental).
#   4. Rsyncs env.sh (API keys) for the duration of the run.
#   5. SSH-runs vidcreate.py with whatever args you pass, streaming output.
#   6. Rsyncs /opt/vidcreate/output/ back to this box.
#   7. Wipes env.sh from the laptop, resumes Gradgrind, releases the lock.
#
# Always restores the laptop on Ctrl-C or any error (trap).
#
# Usage:
#   vidpush.sh [vidcreate.py args...]
#
# Examples:
#   vidpush.sh --town lagos --mode lagos-comedy --count-per-town 5 --render
#   vidpush.sh --primary-clip /opt/vidcreate/input_videos/lagos/danfo.mp4 \
#              --town danfo --mode lagos-comedy --count-per-town 3 --render

set -euo pipefail

KEY=/root/.ssh/proxmox_ed25519
LOCAL_BASE=/opt/vidcreate
REMOTE_BASE=/opt/vidcreate
LOCK_DIR=/var/lock/vidpush
mkdir -p "$LOCK_DIR"

# Hosts in priority order (fastest first). name=ip
declare -A HOSTS=(
  [laptop201]=192.168.8.201
  [laptop202]=192.168.8.202
  [laptop200]=192.168.8.200
)
PRIORITY=(laptop201 laptop202 laptop200)

# ── 1. Pick a host ──────────────────────────────────────────────────
PICKED=""
PICKED_IP=""
for host in "${PRIORITY[@]}"; do
    ip="${HOSTS[$host]}"
    lockfile="$LOCK_DIR/$host.lock"
    # Try to grab the lock without blocking. If we can't, host is busy.
    exec {lockfd}>"$lockfile"
    if ! flock -n "$lockfd"; then
        echo "  $host: already running a vidpush job — skipping"
        eval "exec ${lockfd}>&-"
        continue
    fi
    # Probe load + free RAM via SSH
    state=$(ssh -i "$KEY" -o BatchMode=yes -o ConnectTimeout=5 \
        "root@$ip" "awk '{print \$1}' /proc/loadavg; free -g | awk '/^Mem:/ {print \$7}'" 2>/dev/null || true)
    if [ -z "$state" ]; then
        echo "  $host: unreachable — skipping"
        flock -u "$lockfd"; eval "exec ${lockfd}>&-"
        continue
    fi
    load=$(echo "$state" | sed -n 1p)
    free_g=$(echo "$state" | sed -n 2p)
    # bash float compare via awk
    if awk -v l="$load" 'BEGIN{exit !(l<2.0)}' && [ "${free_g:-0}" -ge 3 ]; then
        PICKED="$host"; PICKED_IP="$ip"
        PICKED_LOCKFD="$lockfd"
        echo "  picked: $host  (load=$load, free=${free_g}Gi, ip=$ip)"
        break
    else
        echo "  $host: too busy (load=$load, free=${free_g}Gi) — skipping"
        flock -u "$lockfd"; eval "exec ${lockfd}>&-"
    fi
done

[ -z "$PICKED" ] && { echo "no laptop available right now"; exit 1; }

# ── 2. Cleanup trap — runs on any exit (success, error, Ctrl-C) ────
cleanup() {
    set +e
    echo
    echo "── cleanup: restoring $PICKED ──"
    # Rsync any output produced before the failure
    rsync -azq -e "ssh -i $KEY" \
        "root@$PICKED_IP:$REMOTE_BASE/output/" \
        "$LOCAL_BASE/output/" 2>/dev/null || true
    # Wipe env.sh from the remote (contains API keys)
    ssh -i "$KEY" -o BatchMode=yes "root@$PICKED_IP" \
        "rm -f $REMOTE_BASE/env.sh" 2>/dev/null || true
    # Resume Gradgrind on the host
    python3 -m gradgrind_processor.pause_worker "$PICKED" --resume 2>/dev/null || true
    flock -u "$PICKED_LOCKFD" 2>/dev/null || true
    eval "exec ${PICKED_LOCKFD}>&-" 2>/dev/null || true
    echo "  done."
}
trap cleanup EXIT INT TERM

# ── 3. Pause gradgrind ──────────────────────────────────────────────
echo "── pausing Gradgrind on $PICKED ──"
cd /opt/fossick-cases  # so the python module imports work
python3 -m gradgrind_processor.pause_worker "$PICKED"

# ── 4. Rsync project (code + manifests cache + input_videos) ────────
echo "── syncing /opt/vidcreate to $PICKED ──"
ssh -i "$KEY" -o BatchMode=yes "root@$PICKED_IP" "mkdir -p $REMOTE_BASE"
rsync -az --info=stats1 -e "ssh -i $KEY" \
    --exclude='output/' \
    --exclude='temp/' \
    --exclude='audio/' \
    --exclude='subtitles/' \
    --exclude='manifests/' \
    --exclude='.git/' \
    --exclude='env.sh' \
    "$LOCAL_BASE/" "root@$PICKED_IP:$REMOTE_BASE/"

# ── 5. Rsync env.sh (API keys) just for this run ────────────────────
if [ -f "$LOCAL_BASE/env.sh" ]; then
    rsync -aq -e "ssh -i $KEY" \
        "$LOCAL_BASE/env.sh" "root@$PICKED_IP:$REMOTE_BASE/env.sh"
    ssh -i "$KEY" -o BatchMode=yes "root@$PICKED_IP" \
        "chmod 600 $REMOTE_BASE/env.sh"
fi

# ── 6. Run vidcreate.py with passed args ───────────────────────────
echo "── running on $PICKED: vidcreate.py $* ──"
# `set +e` so we still run cleanup if vidcreate exits non-zero
set +e
ssh -i "$KEY" -o BatchMode=yes -t "root@$PICKED_IP" \
    "cd $REMOTE_BASE && [ -f env.sh ] && set -a && . ./env.sh && set +a; \
     python3 vidcreate.py $*"
RUN_RC=$?
set -e

# ── 7. Rsync output back ────────────────────────────────────────────
echo "── pulling output/ back ──"
rsync -az --info=stats1 -e "ssh -i $KEY" \
    "root@$PICKED_IP:$REMOTE_BASE/output/" \
    "$LOCAL_BASE/output/"

echo
echo "── vidpush done on $PICKED  (vidcreate exit: $RUN_RC) ──"
exit "$RUN_RC"
