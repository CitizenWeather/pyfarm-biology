"""Data models for biology-level growth predictions and observations."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class GrowthStage(str, Enum):
    """Enumeration of crop growth stages."""
    GERMINATION = "germination"
    SEEDLING = "seedling"
    VEGETATIVE = "vegetative"
    FRUITING = "fruiting"
    HARVEST = "harvest"
    SENESCENCE = "senescence"


class PhenotypeObservation(BaseModel):
    """A recorded observation of a plant's phenotype at a point in time."""

    grow_id: str
    cultivar_name: str
    stage: GrowthStage
    observed_at: datetime
    height_mm: Optional[float] = None
    leaf_count: Optional[int] = None
    color_notes: str = ""
    notes: str = ""


class GrowthPrediction(BaseModel):
    """Predicted harvest timing for a grow."""

    grow_id: str
    cultivar_name: str
    planted_at: datetime
    predicted_harvest_at: datetime
    confidence: float = Field(ge=0.0, le=1.0)
    days_to_harvest: float
    model_version: str = "linear_v1"


class YieldPrediction(BaseModel):
    """Predicted yield for a grow."""

    grow_id: str
    cultivar_name: str
    predicted_weight_g: float
    predicted_quality: str
    confidence: float = Field(ge=0.0, le=1.0)
    based_on_days: int


class CultivarProfile(BaseModel):
    """Species/cultivar-specific growing profile with optimal conditions and expected output."""

    cultivar_name: str
    crop_type: str
    optimal_temp_c: tuple[float, float]
    optimal_rh: tuple[float, float]
    optimal_dli: tuple[float, float]
    typical_days_to_harvest: float
    yield_g_per_sqft: float
