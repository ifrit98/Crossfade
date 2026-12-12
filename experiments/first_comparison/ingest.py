"""Ingest the two synthetic observations and one alternate view."""

from __future__ import annotations

from typing import Annotated, Literal

import numpy as np
import xarray as xr
from pydantic import BaseModel, ConfigDict, Field, model_validator

from crossfade.records import Store

ROLES = ("A", "B", "counterexample")
Positive = Annotated[float, Field(gt=0)]
Nonnegative = Annotated[float, Field(ge=0)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Profile(Strict):
    role: Literal["A", "B"]
    time_unit: Literal["ms", "s"]
    delay: list[float] = Field(min_length=1)
    weight: list[Nonnegative]
    weight_unit: Literal["1", "1/s", "1/ms"]
    convention: Literal["linear_bin_energy", "density_per_time"]
    bin_widths: list[Positive] | None = None
    resolution: Positive | None = None
    width_uncertainty: Nonnegative | None = None

    @model_validator(mode="after")
    def _sampling(self):
        if len(self.weight) != len(self.delay) or any(np.diff(self.delay) <= 0):
            raise ValueError("expected one weight per strictly increasing delay")
        if self.convention == "density_per_time":
            if self.weight_unit != f"1/{self.time_unit}":
                raise ValueError("expected density per declared delay unit")
            if self.bin_widths is None or len(self.bin_widths) != len(self.delay):
                raise ValueError("density requires one bin width per delay in the same time unit")
        elif self.weight_unit != "1" or self.bin_widths is not None:
            raise ValueError("linear bin energy requires dimensionless per-bin weights")
        return self


class View(Strict):
    role: Literal["counterexample"]
    parent: Literal["A"]
    resolution: Positive | None = None


class Cases(Strict):
    scope: Literal["synthetic-engineering-v1"]
    cases: list[Annotated[Profile | View, Field(discriminator="role")]]

    @model_validator(mode="after")
    def _roles(self):
        if sorted(c.role for c in self.cases) != sorted(ROLES):
            raise ValueError("roles must include exactly one A, B and counterexample")
        return self


class Binding(Strict):
    source: str
    profile: str
    parents: list[str]
    resolution_ms: float | None
    width_uncertainty_ms: float | None


def ingest(store: Store, cases: Cases) -> dict[str, Binding]:
    """Preserve native values and units. The control changes only A's declared resolution."""
    rows = {c.role: c for c in cases.cases}
    bindings = {}
    for role in ROLES:
        row = rows[role]
        native = rows[row.parent] if isinstance(row, View) else row
        assert isinstance(native, Profile)
        manifest = {
            "source_system": f"synthetic-profile-{native.role}",
            "data_use": "constructed engineering fixture",
            "capability_label": "C1",
        }
        if isinstance(row, View):
            source_id = bindings["A"].source
            parents = [source_id, bindings["A"].profile]
        else:
            source_id = store.put(native.model_dump(), manifest | {"kind": "observation"}).id
            parents = [source_id]
        store.get(source_id)
        scale = 1000 if native.time_unit == "s" else 1
        weight = np.array(native.weight)
        if native.bin_widths is not None:
            weight *= native.bin_widths
        ds = xr.Dataset(
            {"weight": ("delay", weight, {"units": "1"})},
            coords={"delay": ("delay", np.array(native.delay) * scale, {"units": "ms"})},
        )
        res = row.resolution * scale if row.resolution is not None else None
        unc = native.width_uncertainty
        unc_ms = unc * scale if unc is not None else None
        record = store.put(
            ds,
            manifest
            | {
                "kind": "representation",
                "parents": parents,
                "processing_history": [
                    {
                        "op_id": "fixture.prepare_profile",
                        "op_version": "1",
                        "transform_class": "coordinate",
                        "params": {
                            "profile_convention": "point_weights",
                            "source_convention": native.convention,
                            "source_time_unit": native.time_unit,
                            "resolution_ms": res,
                            "width_uncertainty_ms": unc_ms,
                            "window": "all supplied bins",
                        },
                    }
                ],
            },
        )
        store.get(record.id)
        bindings[role] = Binding(
            source=source_id,
            profile=record.id,
            parents=parents,
            resolution_ms=res,
            width_uncertainty_ms=unc_ms,
        )
    return bindings
