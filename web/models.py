"""Pydantic models for the vidcreate web API."""

from pydantic import BaseModel, Field
from web.config import DEFAULT_PARAMS


class JobParams(BaseModel):
    town: str = Field(..., description="Subject slug, e.g. 'hyena-not-what-disney-told-you'")
    mode: str = Field(default=DEFAULT_PARAMS["mode"])
    source_folder: str = Field(default="", description="NAS subfolder to mount as input, or empty for local input_videos")
    town_display: str = Field(default="", description="Display name override for the AI")
    count_per_town: int = Field(default=DEFAULT_PARAMS["count_per_town"])
    target_duration: int = Field(default=DEFAULT_PARAMS["target_duration"])
    audio_speed: float = Field(default=DEFAULT_PARAMS["audio_speed"])
    generate_music: bool = Field(default=DEFAULT_PARAMS["generate_music"])
    music_volume: float = Field(default=DEFAULT_PARAMS["music_volume"])
    music_prompt: str = Field(default="")
    music_only: bool = Field(default=DEFAULT_PARAMS["music_only"])
    render: bool = Field(default=DEFAULT_PARAMS["render"])
    landscape: bool = Field(default=DEFAULT_PARAMS["landscape"])
    long_form: bool = Field(default=DEFAULT_PARAMS["long_form"])
    tts_voice: str = Field(default="")
    audio_instructions: str = Field(default="")
    seed: int = Field(default=DEFAULT_PARAMS["seed"])
    clip_max_duration: float = Field(default=0)
    clip_filter: str = Field(default="", description="Comma-separated clip filename filters")
    cut_to_beat: bool = Field(default=False)
    beats_per_cut: int = Field(default=4)
    output_dir: str = Field(default="", description="Override output directory")


class CreateJobRequest(BaseModel):
    name: str = Field(..., description="Human-readable job name")
    params: JobParams


class BatchJobRequest(BaseModel):
    name_prefix: str = Field(..., description="Prefix for job names")
    jobs: list[JobParams]


class PresetRequest(BaseModel):
    name: str
    params: JobParams
