"""Growth and yield prediction models."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .models import GrowthPrediction, YieldPrediction
from .profiles import get_profile

# Temperature adjustment bounds
_TEMP_SCALE_MIN = 0.7
_TEMP_SCALE_MAX = 1.3

# DLI adjustment bounds
_DLI_SCALE_MIN = 0.5
_DLI_SCALE_MAX = 1.5


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


class DaysToHarvestPredictor:
    """Predict harvest date for a cultivar based on profile + environmental data.

    Temperature adjustment
    ----------------------
    When *env_mean_temp* is provided the baseline days are scaled by::

        scale = optimal_temp_mid / env_mean_temp

    This captures the biological reality that warmer conditions (within reason)
    accelerate growth.  The scale factor is clamped to [0.7, 1.3] to avoid
    unrealistic extrapolation.
    """

    def predict(
        self,
        cultivar_name: str,
        planted_at: datetime,
        env_mean_temp: float | None = None,
    ) -> GrowthPrediction:
        """Return a :class:`GrowthPrediction` for *cultivar_name*.

        Parameters
        ----------
        cultivar_name:
            Key in the cultivar profiles registry.
        planted_at:
            UTC datetime when planting occurred.
        env_mean_temp:
            Mean air temperature (°C) measured since planting, used to adjust
            the prediction.  ``None`` means no adjustment is applied.
        """
        profile = get_profile(cultivar_name)

        if profile is not None:
            baseline_days = profile.typical_days_to_harvest
            confidence = 0.9

            if env_mean_temp is not None and env_mean_temp > 0:
                optimal_mid = (profile.optimal_temp_c[0] + profile.optimal_temp_c[1]) / 2.0
                scale = _clamp(optimal_mid / env_mean_temp, _TEMP_SCALE_MIN, _TEMP_SCALE_MAX)
                days_to_harvest = baseline_days * scale
            else:
                days_to_harvest = baseline_days
        else:
            # Unknown cultivar: fall back to a generic estimate
            baseline_days = 21.0
            confidence = 0.5
            days_to_harvest = baseline_days

        # Ensure planted_at is timezone-aware
        if planted_at.tzinfo is None:
            planted_at = planted_at.replace(tzinfo=timezone.utc)

        predicted_harvest_at = planted_at + timedelta(days=days_to_harvest)

        return GrowthPrediction(
            grow_id="",  # caller can override; we don't know it here
            cultivar_name=cultivar_name,
            planted_at=planted_at,
            predicted_harvest_at=predicted_harvest_at,
            confidence=confidence,
            days_to_harvest=days_to_harvest,
        )


class YieldPredictor:
    """Predict fresh-weight yield for a grow.

    DLI adjustment
    --------------
    When *mean_dli* is provided the base yield is scaled linearly within the
    cultivar's optimal DLI window, capped to [0.5×, 1.5×] the base value.

    Quality grading
    ---------------
    * **"A"** – mean DLI is within the cultivar's optimal range (or no DLI
      given, so we assume optimal conditions).
    * **"B"** – mean DLI is outside the optimal range.
    """

    def predict(
        self,
        cultivar_name: str,
        sqft: float,
        days_grown: int,
        mean_dli: float | None = None,
    ) -> YieldPrediction:
        """Return a :class:`YieldPrediction` for *cultivar_name*.

        Parameters
        ----------
        cultivar_name:
            Key in the cultivar profiles registry.
        sqft:
            Growing area in square feet.
        days_grown:
            Number of days since planting.
        mean_dli:
            Mean daily light integral (mol/m²/day) over the grow period.
        """
        profile = get_profile(cultivar_name)

        if profile is not None:
            base_yield_g = profile.yield_g_per_sqft * sqft
            confidence = 0.85
            dli_in_range = True

            if mean_dli is not None:
                dli_min, dli_max = profile.optimal_dli
                dli_mid = (dli_min + dli_max) / 2.0

                if dli_mid > 0:
                    scale = _clamp(mean_dli / dli_mid, _DLI_SCALE_MIN, _DLI_SCALE_MAX)
                else:
                    # Zero-light crops (mushrooms) — any light beyond zero is irrelevant
                    scale = 1.0

                predicted_weight_g = base_yield_g * scale
                dli_in_range = dli_min <= mean_dli <= dli_max
            else:
                predicted_weight_g = base_yield_g
        else:
            # Generic fallback
            base_yield_g = 50.0 * sqft
            predicted_weight_g = base_yield_g
            confidence = 0.4
            dli_in_range = True

        quality = "A" if dli_in_range else "B"

        return YieldPrediction(
            grow_id="",
            cultivar_name=cultivar_name,
            predicted_weight_g=predicted_weight_g,
            predicted_quality=quality,
            confidence=confidence,
            based_on_days=days_grown,
        )
