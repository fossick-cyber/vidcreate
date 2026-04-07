"""Video browsing and playback routes."""

import shutil
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from web.config import OUTPUT_DIR

router = APIRouter()


@router.get("/api/videos/{folder_name}")
async def api_list_videos(folder_name: str):
    folder = OUTPUT_DIR / folder_name
    if not folder.exists():
        raise HTTPException(404, f"Folder '{folder_name}' not found")

    videos = []
    for f in sorted(folder.glob("*.mp4")):
        txt_path = f.with_suffix(".txt")
        videos.append({
            "name": f.stem,
            "filename": f.name,
            "size_mb": round(f.stat().st_size / (1024 * 1024), 1),
            "has_description": txt_path.exists(),
        })
    return videos


@router.get("/api/videos/{folder_name}/play/{filename}")
async def api_play_video(folder_name: str, filename: str):
    file_path = OUTPUT_DIR / folder_name / filename
    if not file_path.exists() or not file_path.suffix == ".mp4":
        raise HTTPException(404, "Video not found")
    return FileResponse(str(file_path), media_type="video/mp4")


@router.get("/api/videos/{folder_name}/description/{filename}")
async def api_get_description(folder_name: str, filename: str):
    txt_name = Path(filename).stem + ".txt"
    txt_path = OUTPUT_DIR / folder_name / txt_name
    if not txt_path.exists():
        raise HTTPException(404, "Description not found")
    return {"content": txt_path.read_text(encoding="utf-8", errors="replace")}


@router.delete("/api/videos/{folder_name}/{filename}")
async def api_delete_video(folder_name: str, filename: str):
    file_path = OUTPUT_DIR / folder_name / filename
    if file_path.exists():
        file_path.unlink()
        # Also delete matching txt
        txt_path = file_path.with_suffix(".txt")
        if txt_path.exists():
            txt_path.unlink()
    return {"deleted": filename}


@router.delete("/api/videos/{folder_name}")
async def api_delete_folder(folder_name: str):
    folder = OUTPUT_DIR / folder_name
    if not folder.exists():
        raise HTTPException(404, "Folder not found")
    shutil.rmtree(folder)
    return {"deleted": folder_name}
