"""Tests for pyfarm-biology growth models and predictions."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from pyfarm.biology import (
    DaysToHarvestPredictor,
    GrowthStage,
    PhenotypeObservation,
    PhenotypeStore,
    YieldPredictor,
    get_profile,
    list_profiles,
    register_profile,
)
from pyfarm.biology.models import CultivarProfile


# ---------------------------------------------------------------------------
# Profile registry tests
# ---------------------------------------------------------------------------


def test_get_profile_oyster_mushroom():
    """get_profile returns a valid CultivarProfile for 'oyster_mushroom'."""
    profile = get_profile("oyster_mushroom")
    assert profile is not None
    assert profile.cultivar_name == "oyster_mushroom"
    assert profile.crop_type == "mushroom"
    # Optimal temperature should be 18–24 °C
    assert profile.optimal_temp_c == (18.0, 24.0)
    # Humidity should be high for oyster mushrooms
    assert profile.optimal_rh[0] >= 80.0
    assert profile.optimal_rh[1] <= 100.0
    # Days-to-harvest in reasonable range
    assert 10 <= profile.typical_days_to_harvest <= 30


def test_get_profile_unknown_returns_none():
    """get_profile returns None for an unregistered cultivar name."""
    assert get_profile("does_not_exist_xyz") is None


def test_list_profiles_contains_all_builtins():
    """list_profiles returns at least the 6 built-in profiles."""
    profiles = list_profiles()
    names = {p.cultivar_name for p in profiles}
    expected = {
        "oyster_mushroom",
        "shiitake",
        "sunflower_microgreens",
        "radish_microgreens",
        "basil",
        "lettuce",
    }
    assert expected.issubset(names), f"Missing profiles: {expected - names}"


def test_register_profile_adds_to_registry():
    """register_profile makes a new profile retrievable via get_profile."""
    custom = CultivarProfile(
        cultivar_name="test_custom_herb",
        crop_type="microgreen",
        optimal_temp_c=(20.0, 26.0),
        optimal_rh=(55.0, 70.0),
        optimal_dli=(14.0, 18.0),
        typical_days_to_harvest=14.0,
        yield_g_per_sqft=75.0,
    )
    register_profile(custom)
    retrieved = get_profile("test_custom_herb")
    assert retrieved is not None
    assert retrieved.typical_days_to_harvest == 14.0


# ---------------------------------------------------------------------------
# DaysToHarvestPredictor tests
# ---------------------------------------------------------------------------


def test_days_to_harvest_known_cultivar():
    """Predictor returns expected days for a known cultivar without temp adjustment."""
    predictor = DaysToHarvestPredictor()
    planted_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    result = predictor.predict("radish_microgreens", planted_at)

    profile = get_profile("radish_microgreens")
    assert result.days_to_harvest == profile.typical_days_to_harvest
    assert result.confidence == 0.9
    assert result.cultivar_name == "radish_microgreens"
    assert result.planted_at == planted_at


def test_days_to_harvest_temperature_higher_than_optimal_reduces_days():
    """Higher temperature (above optimal_mid) should reduce days to harvest."""
    predictor = DaysToHarvestPredictor()
    planted_at = datetime(2026, 1, 1, tzinfo=timezone.utc)

    profile = get_profile("oyster_mushroom")
    optimal_mid = (profile.optimal_temp_c[0] + profile.optimal_temp_c[1]) / 2.0
    hot_temp = optimal_mid + 4.0  # warmer than optimal

    result_no_adj = predictor.predict("oyster_mushroom", planted_at)
    result_hot = predictor.predict("oyster_mushroom", planted_at, env_mean_temp=hot_temp)

    # Warmer environment => shorter grow time
    assert result_hot.days_to_harvest < result_no_adj.days_to_harvest


def test_days_to_harvest_temperature_lower_than_optimal_increases_days():
    """Lower temperature (below optimal_mid) should increase days to harvest."""
    predictor = DaysToHarvestPredictor()
    planted_at = datetime(2026, 1, 1, tzinfo=timezone.utc)

    profile = get_profile("lettuce")
    optimal_mid = (profile.optimal_temp_c[0] + profile.optimal_temp_c[1]) / 2.0
    cold_temp = optimal_mid - 4.0  # cooler than optimal

    result_no_adj = predictor.predict("lettuce", planted_at)
    result_cold = predictor.predict("lettuce", planted_at, env_mean_temp=cold_temp)

    assert result_cold.days_to_harvest > result_no_adj.days_to_harvest


def test_days_to_harvest_unknown_cultivar_returns_low_confidence():
    """Unknown cultivar falls back to generic estimate with confidence 0.5."""
    predictor = DaysToHarvestPredictor()
    planted_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    result = predictor.predict("unknown_plant_xyz", planted_at)

    assert result.confidence == 0.5
    assert result.days_to_harvest > 0


# ---------------------------------------------------------------------------
# YieldPredictor tests
# ---------------------------------------------------------------------------


def test_yield_predictor_scales_with_sqft():
    """Predicted yield should scale linearly with growing area."""
    predictor = YieldPredictor()

    result_1sqft = predictor.predict("sunflower_microgreens", sqft=1.0, days_grown=10)
    result_4sqft = predictor.predict("sunflower_microgreens", sqft=4.0, days_grown=10)

    assert pytest.approx(result_4sqft.predicted_weight_g) == result_1sqft.predicted_weight_g * 4


def test_yield_predictor_dli_within_range_gives_quality_a():
    """DLI within optimal range should produce quality 'A'."""
    predictor = YieldPredictor()
    profile = get_profile("sunflower_microgreens")
    optimal_mid = (profile.optimal_dli[0] + profile.optimal_dli[1]) / 2.0

    result = predictor.predict(
        "sunflower_microgreens", sqft=2.0, days_grown=10, mean_dli=optimal_mid
    )
    assert result.predicted_quality == "A"


def test_yield_predictor_dli_out_of_range_gives_quality_b():
    """DLI outside optimal range should produce quality 'B'."""
    predictor = YieldPredictor()
    profile = get_profile("sunflower_microgreens")
    # way below minimum DLI
    low_dli = profile.optimal_dli[0] - 5.0
    if low_dli < 0:
        low_dli = 0.0

    result = predictor.predict(
        "sunflower_microgreens", sqft=2.0, days_grown=10, mean_dli=low_dli
    )
    assert result.predicted_quality == "B"


# ---------------------------------------------------------------------------
# PhenotypeStore tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_phenotype_store_record_observation():
    """record_observation calls insert_event on the storage backend."""
    mock_storage = MagicMock()
    mock_storage.insert_event = AsyncMock(return_value=None)

    store = PhenotypeStore(mock_storage)
    obs = PhenotypeObservation(
        grow_id="grow-001",
        cultivar_name="oyster_mushroom",
        stage=GrowthStage.GERMINATION,
        observed_at=datetime(2026, 3, 15, 12, 0, tzinfo=timezone.utc),
        height_mm=5.0,
        leaf_count=None,
        notes="Looking healthy",
    )

    result = await store.record_observation(obs)

    # Should return the original observation unchanged
    assert result is obs
    # insert_event should have been called once
    mock_storage.insert_event.assert_called_once()

    call_kwargs = mock_storage.insert_event.call_args.kwargs
    assert call_kwargs["event_type"] == "phenotype"
    assert call_kwargs["event_kind"] == "system"
    assert call_kwargs["data"]["grow_id"] == "grow-001"
    assert call_kwargs["data"]["cultivar_name"] == "oyster_mushroom"
    assert call_kwargs["data"]["stage"] == "germination"


@pytest.mark.asyncio
async def test_phenotype_store_get_observations():
    """get_observations deserialises events returned by the backend."""
    obs_data = {
        "grow_id": "grow-002",
        "cultivar_name": "basil",
        "stage": "vegetative",
        "observed_at": "2026-04-01T09:00:00+00:00",
        "height_mm": 35.0,
        "leaf_count": 4,
        "color_notes": "dark green",
        "notes": "",
    }
    fake_event = {"data": obs_data}

    mock_storage = MagicMock()
    mock_storage.get_events = AsyncMock(return_value=[fake_event])

    store = PhenotypeStore(mock_storage)
    start = datetime(2026, 4, 1, tzinfo=timezone.utc)
    end = datetime(2026, 4, 2, tzinfo=timezone.utc)

    results = await store.get_observations("grow-002", start, end)

    assert len(results) == 1
    obs = results[0]
    assert obs.grow_id == "grow-002"
    assert obs.cultivar_name == "basil"
    assert obs.stage == GrowthStage.VEGETATIVE
    assert obs.height_mm == 35.0
    assert obs.leaf_count == 4
    assert obs.color_notes == "dark green"
