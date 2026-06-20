"""Built-in cultivar profiles registry for common crops."""

from __future__ import annotations

from .models import CultivarProfile

# Registry of known cultivar profiles, keyed by cultivar_name
_REGISTRY: dict[str, CultivarProfile] = {}


def _make_profile(
    cultivar_name: str,
    crop_type: str,
    optimal_temp_c: tuple[float, float],
    optimal_rh: tuple[float, float],
    optimal_dli: tuple[float, float],
    typical_days_to_harvest: float,
    yield_g_per_sqft: float,
) -> CultivarProfile:
    return CultivarProfile(
        cultivar_name=cultivar_name,
        crop_type=crop_type,
        optimal_temp_c=optimal_temp_c,
        optimal_rh=optimal_rh,
        optimal_dli=optimal_dli,
        typical_days_to_harvest=typical_days_to_harvest,
        yield_g_per_sqft=yield_g_per_sqft,
    )


# ---- Built-in profiles -------------------------------------------------------

_BUILTIN_PROFILES: list[CultivarProfile] = [
    _make_profile(
        cultivar_name="oyster_mushroom",
        crop_type="mushroom",
        optimal_temp_c=(18.0, 24.0),
        optimal_rh=(85.0, 95.0),
        optimal_dli=(0.0, 2.0),   # mushrooms need very little light
        typical_days_to_harvest=17.5,  # 14–21 days
        yield_g_per_sqft=170.0,
    ),
    _make_profile(
        cultivar_name="shiitake",
        crop_type="mushroom",
        optimal_temp_c=(15.0, 21.0),
        optimal_rh=(80.0, 90.0),
        optimal_dli=(0.5, 3.0),
        typical_days_to_harvest=60.0,  # fruiting after colonization; block grow
        yield_g_per_sqft=140.0,
    ),
    _make_profile(
        cultivar_name="sunflower_microgreens",
        crop_type="microgreen",
        optimal_temp_c=(20.0, 25.0),
        optimal_rh=(50.0, 70.0),
        optimal_dli=(12.0, 16.0),
        typical_days_to_harvest=10.0,  # 8–12 days
        yield_g_per_sqft=110.0,
    ),
    _make_profile(
        cultivar_name="radish_microgreens",
        crop_type="microgreen",
        optimal_temp_c=(18.0, 24.0),
        optimal_rh=(50.0, 70.0),
        optimal_dli=(10.0, 16.0),
        typical_days_to_harvest=7.0,   # 5–9 days
        yield_g_per_sqft=95.0,
    ),
    _make_profile(
        cultivar_name="basil",
        crop_type="microgreen",
        optimal_temp_c=(22.0, 28.0),
        optimal_rh=(50.0, 65.0),
        optimal_dli=(14.0, 20.0),
        typical_days_to_harvest=21.0,  # 18–25 days
        yield_g_per_sqft=80.0,
    ),
    _make_profile(
        cultivar_name="lettuce",
        crop_type="microgreen",
        optimal_temp_c=(16.0, 22.0),
        optimal_rh=(50.0, 70.0),
        optimal_dli=(12.0, 17.0),
        typical_days_to_harvest=28.0,  # 25–35 days depending on type
        yield_g_per_sqft=130.0,
    ),
]

# Populate registry from built-ins
for _profile in _BUILTIN_PROFILES:
    _REGISTRY[_profile.cultivar_name] = _profile


# ---- Public API --------------------------------------------------------------


def get_profile(cultivar_name: str) -> CultivarProfile | None:
    """Return the profile for *cultivar_name*, or ``None`` if not found."""
    return _REGISTRY.get(cultivar_name)


def list_profiles() -> list[CultivarProfile]:
    """Return all registered cultivar profiles."""
    return list(_REGISTRY.values())


def register_profile(profile: CultivarProfile) -> None:
    """Add or replace a cultivar profile in the registry."""
    _REGISTRY[profile.cultivar_name] = profile
