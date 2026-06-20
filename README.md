# pyfarm-biology

Species-specific growth models, days-to-harvest predictions, and yield forecasts for the [pyfarm](https://github.com/pyfarm) platform.

## Overview

`pyfarm-biology` provides:

- **Cultivar profiles** — per-species optimal temperature, humidity, DLI, harvest timing, and yield data for common crops (oyster mushroom, shiitake, sunflower/radish microgreens, basil, lettuce).
- **Days-to-harvest predictor** — linear model adjusted by environmental temperature.
- **Yield predictor** — area-based yield estimate adjusted by daily light integral (DLI).
- **Phenotype store** — async persistence of in-field observations via any `pyfarm-storage` backend.

## Installation

```bash
pip install pyfarm-biology
```

Or in development mode (from the repo root):

```bash
pip install -e ".[dev]"
```

## Quick start

```python
from datetime import datetime, timezone
from pyfarm.biology import (
    DaysToHarvestPredictor,
    YieldPredictor,
    get_profile,
    list_profiles,
)

# Look up a cultivar profile
profile = get_profile("oyster_mushroom")
print(profile.typical_days_to_harvest)  # 17.5

# Predict harvest date with a temperature adjustment
predictor = DaysToHarvestPredictor()
result = predictor.predict(
    cultivar_name="oyster_mushroom",
    planted_at=datetime(2026, 6, 1, tzinfo=timezone.utc),
    env_mean_temp=22.0,  # °C
)
print(result.predicted_harvest_at)
print(f"Confidence: {result.confidence:.0%}")

# Predict yield
yp = YieldPredictor()
yield_result = yp.predict(
    cultivar_name="sunflower_microgreens",
    sqft=4.0,
    days_grown=10,
    mean_dli=14.0,
)
print(f"Predicted yield: {yield_result.predicted_weight_g:.1f} g  (grade {yield_result.predicted_quality})")
```

## Cultivar profiles

| Cultivar | Crop type | Optimal temp (°C) | Optimal RH (%) | Days to harvest |
|---|---|---|---|---|
| `oyster_mushroom` | mushroom | 18–24 | 85–95 | 17.5 |
| `shiitake` | mushroom | 15–21 | 80–90 | 60 |
| `sunflower_microgreens` | microgreen | 20–25 | 50–70 | 10 |
| `radish_microgreens` | microgreen | 18–24 | 50–70 | 7 |
| `basil` | microgreen | 22–28 | 50–65 | 21 |
| `lettuce` | microgreen | 16–22 | 50–70 | 28 |

### Registering a custom profile

```python
from pyfarm.biology import register_profile
from pyfarm.biology.models import CultivarProfile

register_profile(CultivarProfile(
    cultivar_name="cherry_tomato",
    crop_type="fruiting",
    optimal_temp_c=(20.0, 26.0),
    optimal_rh=(60.0, 75.0),
    optimal_dli=(20.0, 30.0),
    typical_days_to_harvest=70.0,
    yield_g_per_sqft=350.0,
))
```

## Recording phenotype observations

```python
import asyncio
from datetime import datetime, timezone
from pyfarm.biology import GrowthStage, PhenotypeObservation, PhenotypeStore
from pyfarm.storage.sqlite_backend import SQLiteBackend

async def main():
    storage = SQLiteBackend("grows.db")
    store = PhenotypeStore(storage)

    obs = PhenotypeObservation(
        grow_id="grow-42",
        cultivar_name="oyster_mushroom",
        stage=GrowthStage.FRUITING,
        observed_at=datetime.now(timezone.utc),
        height_mm=45.0,
        notes="Pin formation excellent",
    )
    await store.record_observation(obs)

asyncio.run(main())
```

## Development

```bash
# Install with dev extras
pip install -e ".[dev]"

# Run tests
pytest tests/
```

## Architecture

`pyfarm-biology` is a namespace package under the `pyfarm.*` umbrella and follows the same src-layout convention as the other pyfarm libraries.

```
src/pyfarm/biology/
    __init__.py       # public re-exports
    models.py         # Pydantic models (GrowthStage, GrowthPrediction, …)
    profiles.py       # cultivar registry + get_profile / list_profiles
    predictors.py     # DaysToHarvestPredictor, YieldPredictor
    store.py          # PhenotypeStore (async, StorageBackend-backed)
```
