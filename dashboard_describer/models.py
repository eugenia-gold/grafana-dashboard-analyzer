"""
Domain models for Grafana dashboard descriptions.

All models are Pydantic v2, frozen, with camelCase alias support.
"""
from __future__ import annotations

from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel


class _Base(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="ignore",
        alias_generator=to_camel,
        populate_by_name=True,
    )


class GridPos(_Base):
    x: Optional[int] = 0
    y: Optional[int] = 0
    w: Optional[int] = 12
    h: Optional[int] = 9


class ThresholdStep(_Base):
    color: str = "green"
    value: Optional[float] = None


class Thresholds(_Base):
    mode: str = "absolute"
    steps: List[ThresholdStep] = []


class QueryModel(_Base):
    ref_id: str = "A"
    expr: Optional[str] = None
    legend_format: Optional[str] = None
    datasource: Optional[str] = None

    @field_validator("datasource", mode="before")
    @classmethod
    def _normalize_datasource(cls, v: Any) -> Optional[str]:
        if isinstance(v, dict):
            return v.get("uid") or v.get("type") or None
        return v or None


class VariableModel(_Base):
    name: str = ""
    type: str = "query"
    query: Optional[str] = None
    datasource: Optional[str] = None

    @field_validator("datasource", mode="before")
    @classmethod
    def _normalize_datasource(cls, v: Any) -> Optional[str]:
        if isinstance(v, dict):
            return v.get("uid") or v.get("type") or None
        return v or None


class PanelModel(_Base):
    id: Optional[int] = None
    title: str = ""
    type: str = ""
    description: Optional[str] = None
    grid_pos: GridPos = Field(default_factory=GridPos)
    datasource: Optional[str] = None
    queries: List[QueryModel] = []
    unit: Optional[str] = None
    min: Optional[float] = None
    max: Optional[float] = None
    thresholds: Optional[Thresholds] = None
    is_supported: bool = True
    unsupported_message: str = ""

    @field_validator("datasource", mode="before")
    @classmethod
    def _normalize_datasource(cls, v: Any) -> Optional[str]:
        if isinstance(v, dict):
            return v.get("uid") or v.get("type") or None
        return v or None


class RowModel(_Base):
    title: str = "Default"
    panels: List[PanelModel] = []


class DashboardModel(_Base):
    title: str = ""
    description: Optional[str] = None
    tags: List[str] = []
    time_from: Optional[str] = None
    time_to: Optional[str] = None
    refresh: Optional[str] = None
    variables: List[VariableModel] = []
    rows: List[RowModel] = []
