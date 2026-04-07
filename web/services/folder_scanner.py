"""Scan input video folders from local disk and NAS."""

from pathlib import Path
from web.config import INPUT_DIR, NAS_ROOT, OUTPUT_DIR

VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm"}


def scan_local_inputs() -> list[dict]:
    """Scan input_videos/ for folders with video clips."""
    folders = []
    if not INPUT_DIR.exists():
        return folders
    for p in sorted(INPUT_DIR.iterdir()):
        if p.is_dir():
            clips = [f for f in p.rglob("*") if f.suffix.lower() in VIDEO_EXTENSIONS]
            if clips:
                folders.append({
                    "name": p.name,
                    "path": str(p),
                    "source": "local",
                    "clip_count": len(clips),
                    "sample_clips": [c.name for c in clips[:5]],
                })
    return folders


def scan_nas_folders() -> list[dict]:
    """Scan NAS root for folders with video clips."""
    folders = []
    try:
        if not NAS_ROOT.exists():
            return folders
        for p in sorted(NAS_ROOT.iterdir()):
            if p.is_dir():
                clips = [f for f in p.rglob("*") if f.suffix.lower() in VIDEO_EXTENSIONS]
                if clips:
                    folders.append({
                        "name": p.name,
                        "path": str(p),
                        "source": "nas",
                        "clip_count": len(clips),
                        "sample_clips": [c.name for c in clips[:5]],
                    })
    except (PermissionError, OSError):
        pass
    return folders


def scan_output_folders() -> list[dict]:
    """Scan output/ for completed video folders."""
    folders = []
    if not OUTPUT_DIR.exists():
        return folders
    for p in sorted(OUTPUT_DIR.iterdir()):
        if p.is_dir():
            mp4s = list(p.glob("*.mp4"))
            txts = list(p.glob("*.txt"))
            if mp4s:
                total_size = sum(f.stat().st_size for f in mp4s)
                folders.append({
                    "name": p.name,
                    "path": str(p),
                    "video_count": len(mp4s),
                    "txt_count": len(txts),
                    "total_size_mb": round(total_size / (1024 * 1024), 1),
                    "videos": [f.name for f in sorted(mp4s)],
                })
        elif p.suffix == ".mp4":
            folders.append({
                "name": p.name,
                "path": str(p),
                "video_count": 1,
                "txt_count": 0,
                "total_size_mb": round(p.stat().st_size / (1024 * 1024), 1),
                "videos": [p.name],
            })
    return folders


def get_folder_clips(folder_name: str, source: str = "local") -> list[dict]:
    """Get clip details for a specific folder."""
    if source == "nas":
        folder = NAS_ROOT / folder_name
    else:
        folder = INPUT_DIR / folder_name

    if not folder.exists():
        return []

    clips = []
    for f in sorted(folder.rglob("*")):
        if f.suffix.lower() in VIDEO_EXTENSIONS:
            clips.append({
                "name": f.name,
                "path": str(f.relative_to(folder)),
                "size_mb": round(f.stat().st_size / (1024 * 1024), 1),
            })
    return clips
