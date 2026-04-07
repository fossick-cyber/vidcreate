"""Folder browsing routes — input folders, NAS, output."""

from fastapi import APIRouter
from web.services.folder_scanner import (
    scan_local_inputs,
    scan_nas_folders,
    scan_output_folders,
    get_folder_clips,
)

router = APIRouter()


@router.get("/api/folders/input")
async def api_input_folders():
    return scan_local_inputs()


@router.get("/api/folders/nas")
async def api_nas_folders():
    return scan_nas_folders()


@router.get("/api/folders/output")
async def api_output_folders():
    return scan_output_folders()


@router.get("/api/folders/{folder_name}/clips")
async def api_folder_clips(folder_name: str, source: str = "local"):
    return get_folder_clips(folder_name, source)
