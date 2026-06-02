from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional
from uuid import uuid4

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator

UiMode = Literal["browse", "forge", "navigate", "compose"]
CommandKind = Literal[
    "generate.3d_asset",
    "capabilities.get",
    "tasks.get",
    "tasks.list",
    "assets.get",
    "assets.list",
    "docs.read",
]
TaskStatus = Literal["queued", "running", "succeeded", "failed", "cancelled"]
OutputFormat = Literal["ply", "spz", "glb", "obj"]
Quality = Literal["standard", "high"]
EngineName = Literal["stub", "lito-mlx"]


class CommandEnvelope(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    api_version: str = "1.0"
    command_id: str = Field(default_factory=lambda: str(uuid4()))
    actor: str = "unknown"
    command: CommandKind = Field(validation_alias=AliasChoices("command", "kind"))
    mode: UiMode = "forge"
    payload: Dict[str, Any] = Field(default_factory=dict)
    provenance: Dict[str, Any] = Field(default_factory=dict)
    options: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("api_version")
    @classmethod
    def api_version_supported(cls, value: str) -> str:
        if value not in {"1.0", "v1"}:
            raise ValueError("api_version must be '1.0' or compatibility alias 'v1'")
        return value

    def to_command_dict(self) -> Dict[str, Any]:
        data = self.model_dump()
        data["api_version"] = "1.0"
        data["kind"] = self.command
        return data


class GeneratePayload(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    input_paths: List[str] = Field(default_factory=list, validation_alias=AliasChoices("input_paths", "image_paths"))
    output_format: OutputFormat = "ply"
    quality: Quality = "standard"
    mint_as_card: bool = Field(default=True, validation_alias=AliasChoices("mint_as_card", "mint_card"))
    queue: bool = True
    engine: Optional[EngineName] = None
    remove_background: bool = True
    crop: bool = True
    keep_optical_axis: bool = True
    sampling_steps: Optional[int] = None
    cfg_scale: Optional[float] = None
    seed: Optional[int] = None
    source_index: Optional[int] = None

    @model_validator(mode="before")
    @classmethod
    def accept_legacy_image_path(cls, data: Any) -> Any:
        if isinstance(data, dict) and "input_paths" not in data and "image_paths" not in data and "image_path" in data:
            next_data = dict(data)
            next_data["input_paths"] = [str(next_data["image_path"])]
            return next_data
        return data

    @field_validator("input_paths")
    @classmethod
    def input_paths_not_empty(cls, value: List[str]) -> List[str]:
        cleaned = [item.strip() for item in value if item and item.strip()]
        if not cleaned:
            raise ValueError("input_paths must contain at least one path")
        return cleaned

    @field_validator("sampling_steps")
    @classmethod
    def sampling_steps_reasonable(cls, value: Optional[int]) -> Optional[int]:
        if value is not None and not 1 <= value <= 80:
            raise ValueError("sampling_steps must be between 1 and 80")
        return value

    @field_validator("cfg_scale")
    @classmethod
    def cfg_scale_reasonable(cls, value: Optional[float]) -> Optional[float]:
        if value is not None and not 0.1 <= value <= 20.0:
            raise ValueError("cfg_scale must be between 0.1 and 20.0")
        return value


class TaskRecord(BaseModel):
    task_id: str
    command_id: str
    status: TaskStatus
    stage: str
    progress: float
    request: Dict[str, Any]
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    created_at: str
    updated_at: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None


class AssetRecord(BaseModel):
    asset_id: str
    task_id: str
    kind: str
    path: str
    format: str
    sha256: str
    bytes: int
    created_at: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class EventRecord(BaseModel):
    event_id: str
    task_id: Optional[str] = None
    type: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    created_at: str


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()
