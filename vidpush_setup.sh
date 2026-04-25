#!/bin/bash
# vidpush_setup — one-time per-laptop bootstrap. Installs the system + Python
# deps that vidcreate.py needs so the laptop can render videos when vidpush
# dispatches a job to it. Re-runnable; safe to invoke when already set up.
#
# Usage (from this fossick-cases box):
#   bash /opt/vidcreate/vidpush_setup.sh         # all 3 laptops
#   bash /opt/vidcreate/vidpush_setup.sh laptop201   # just one

set -euo pipefail

KEY=/root/.ssh/proxmox_ed25519

declare -A HOSTS=(
  [laptop201]=192.168.8.201
  [laptop202]=192.168.8.202
  [laptop200]=192.168.8.200
)

if [ $# -gt 0 ]; then
    TARGETS=("$@")
else
    TARGETS=(laptop200 laptop201 laptop202)
fi

for host in "${TARGETS[@]}"; do
    ip="${HOSTS[$host]:-}"
    [ -z "$ip" ] && { echo "unknown host: $host"; continue; }
    echo "── $host ($ip) ──"
    ssh -i "$KEY" -o BatchMode=yes "root@$ip" bash -s <<'REMOTE'
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

# 1. System packages (ffmpeg + fonts + libsndfile + pip)
apt-get update -qq
apt-get install -y -qq ffmpeg fonts-noto libsndfile1 python3-pip rsync >/dev/null

# 2. Python deps (matches /opt/vidcreate/requirements.txt). The
# `--ignore-installed` is needed on Debian 13 because some transitive
# deps (e.g. typing_extensions) ship without a RECORD file from apt
# and pip refuses to uninstall them otherwise.
pip install --break-system-packages --ignore-installed -q \
    'openai>=1.75.0' 'requests>=2.31.0' 'google-genai>=1.0.0' \
    'anthropic>=0.40.0' 'fal-client>=0.10.0' 'librosa>=0.10.0' \
    'google-api-python-client>=2.0.0' 'google-auth-oauthlib>=1.0.0' \
    'google-auth-httplib2>=0.1.0'

# 3. Sanity check
ffmpeg -version 2>&1 | head -1
python3 -c "import openai, requests, librosa, anthropic, google.genai, fal_client; print('python deps ok')"
mkdir -p /opt/vidcreate
echo "  ✓ $(hostname) ready for vidpush"
REMOTE
done

echo
echo "── done. Test with:"
echo "   /opt/vidcreate/vidpush.sh --dry-run --town test --count-per-town 1"
