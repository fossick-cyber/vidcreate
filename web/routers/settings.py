"""Settings and presets routes."""

import uuid
from fastapi import APIRouter, HTTPException
from web.config import MODES, TTS_VOICES, DEFAULT_PARAMS
from web.models import PresetRequest
from web.database import save_preset, list_presets, delete_preset

router = APIRouter()


@router.get("/api/settings")
async def api_settings():
    return {
        "modes": MODES,
        "tts_voices": TTS_VOICES,
        "defaults": DEFAULT_PARAMS,
    }


@router.get("/api/presets")
async def api_list_presets():
    return list_presets()


@router.post("/api/presets")
async def api_save_preset(req: PresetRequest):
    preset_id = str(uuid.uuid4())
    save_preset(preset_id, req.name, req.params.model_dump())
    return {"id": preset_id, "name": req.name}


@router.delete("/api/presets/{preset_id}")
async def api_delete_preset(preset_id: str):
    delete_preset(preset_id)
    return {"deleted": preset_id}
