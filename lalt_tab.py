from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class GridSpec:
    lat_count: int
    lon_count: int
    lat_start: float
    lat_step: float
    lon_start: float
    lon_step: float


@dataclass(frozen=True)
class SampledGrid:
    elevation_km: np.ndarray
    latitudes: np.ndarray
    longitudes: np.ndarray
    lat_step: float
    lon_step: float

    def recenter_longitudes(self) -> "SampledGrid":
        wrapped_longitudes = ((self.longitudes + 180.0) % 360.0) - 180.0
        order = np.argsort(wrapped_longitudes)
        return SampledGrid(
            elevation_km=self.elevation_km[:, order],
            latitudes=self.latitudes,
            longitudes=wrapped_longitudes[order].astype(np.float32, copy=False),
            lat_step=self.lat_step,
            lon_step=self.lon_step,
        )


ROW_BYTES = 30
LAT_COUNT = 2880
LON_COUNT = 5760
LAT_START = 89.96875
LAT_STEP = -0.0625
LON_START = 0.03125
LON_STEP = 0.0625
ELEVATION_SLICE = slice(20, 29)
ELEVATION_UNIT = "km"

GRID_SPEC = GridSpec(
    lat_count=LAT_COUNT,
    lon_count=LON_COUNT,
    lat_start=LAT_START,
    lat_step=LAT_STEP,
    lon_start=LON_START,
    lon_step=LON_STEP,
)
FULL_EXTENT = (0.0, 360.0, -90.0, 90.0)
CENTERED_EXTENT = (-180.0, 180.0, -90.0, 90.0)


def _field_bytes(records: np.ndarray, field: slice) -> np.ndarray:
    contiguous = np.ascontiguousarray(records)
    width = field.stop - field.start
    chars = contiguous.view("S1").reshape(contiguous.shape + (contiguous.dtype.itemsize,))
    values = chars[..., field.start:field.stop]
    return values.reshape(-1, width).view(f"S{width}").reshape(contiguous.shape)


def _field_as_float(records: np.ndarray, field: slice, dtype: np.dtype = np.float32) -> np.ndarray:
    return np.char.strip(_field_bytes(records, field)).astype(dtype)


class LaltGrid:
    def __init__(self, tab_path: Path) -> None:
        self.tab_path = tab_path
        self.grid = GRID_SPEC
        self.records = np.memmap(
            tab_path,
            dtype=f"S{ROW_BYTES}",
            mode="r",
            shape=(LAT_COUNT, LON_COUNT),
        )

    def sample(self, lat_stride: int = 1, lon_stride: int = 1) -> SampledGrid:
        sampled_records = self.records[::lat_stride, ::lon_stride]
        elevation_km = _field_as_float(sampled_records, ELEVATION_SLICE)

        lat_indices = np.arange(0, self.grid.lat_count, lat_stride, dtype=np.int32)
        lon_indices = np.arange(0, self.grid.lon_count, lon_stride, dtype=np.int32)
        latitudes = self.grid.lat_start + (self.grid.lat_step * lat_indices)
        longitudes = self.grid.lon_start + (self.grid.lon_step * lon_indices)

        return SampledGrid(
            elevation_km=elevation_km,
            latitudes=latitudes.astype(np.float32, copy=False),
            longitudes=longitudes.astype(np.float32, copy=False),
            lat_step=self.grid.lat_step * lat_stride,
            lon_step=self.grid.lon_step * lon_stride,
        )
