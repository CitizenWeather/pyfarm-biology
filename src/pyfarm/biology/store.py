"""Persistent storage for phenotype observations."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pyfarm.storage.backend import StorageBackend

from .models import GrowthStage, PhenotypeObservation

_EVENT_TYPE = "phenotype"
_EVENT_KIND = "system"


class PhenotypeStore:
    """Records and retrieves :class:`~pyfarm.biology.models.PhenotypeObservation` objects.

    Observations are persisted via a :class:`~pyfarm.storage.backend.StorageBackend`
    using the generic ``insert_event`` / ``get_events`` interface so that any
    backend implementation (SQLite, Postgres, …) works transparently.
    """

    def __init__(self, storage: StorageBackend) -> None:
        self._storage = storage

    async def record_observation(
        self, obs: PhenotypeObservation
    ) -> PhenotypeObservation:
        """Persist *obs* and return it unchanged.

        The observation is serialised as JSON and stored as an event with
        ``event_type="phenotype"`` and ``event_kind="system"``.
        """
        data = {
            "grow_id": obs.grow_id,
            "cultivar_name": obs.cultivar_name,
            "stage": obs.stage.value,
            "observed_at": obs.observed_at.isoformat(),
            "height_mm": obs.height_mm,
            "leaf_count": obs.leaf_count,
            "color_notes": obs.color_notes,
            "notes": obs.notes,
        }

        await self._storage.insert_event(
            event_type=_EVENT_TYPE,
            event_kind=_EVENT_KIND,
            message=f"phenotype observation for grow {obs.grow_id}",
            timestamp=obs.observed_at
            if obs.observed_at.tzinfo is not None
            else obs.observed_at.replace(tzinfo=timezone.utc),
            data=data,
        )

        return obs

    async def get_observations(
        self,
        grow_id: str,
        start: datetime,
        end: datetime,
    ) -> list[PhenotypeObservation]:
        """Return all observations for *grow_id* within [start, end].

        Relies on :py:meth:`StorageBackend.get_events` which filters by time
        range.  Results are additionally filtered by ``grow_id`` because the
        storage backend may not support that filter natively.
        """
        events = await self._storage.get_events(
            grow_id=grow_id,
            start_time=start,
            end_time=end,
            event_kind=_EVENT_KIND,
        )

        observations: list[PhenotypeObservation] = []
        for event in events:
            # Events may carry their data payload in different positions
            # depending on backend; try common shapes.
            raw: dict | None = None
            if isinstance(event, dict):
                raw = event.get("data")
                if isinstance(raw, str):
                    try:
                        raw = json.loads(raw)
                    except (json.JSONDecodeError, TypeError):
                        raw = None

            if raw is None:
                continue

            # Filter by grow_id
            if raw.get("grow_id") != grow_id:
                continue

            try:
                obs = PhenotypeObservation(
                    grow_id=raw["grow_id"],
                    cultivar_name=raw["cultivar_name"],
                    stage=GrowthStage(raw["stage"]),
                    observed_at=datetime.fromisoformat(raw["observed_at"]),
                    height_mm=raw.get("height_mm"),
                    leaf_count=raw.get("leaf_count"),
                    color_notes=raw.get("color_notes", ""),
                    notes=raw.get("notes", ""),
                )
                observations.append(obs)
            except (KeyError, ValueError):
                # Malformed event; skip it
                continue

        return observations
