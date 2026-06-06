from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from lalt_tab import CENTERED_EXTENT, ELEVATION_UNIT, LaltGrid, SampledGrid


@dataclass(frozen=True)
class LandingSite:
    name: str
    latitude: float
    longitude: float
    marker: str
    size: float


APOLLO_11_SITE = LandingSite(
    name="アポロ11",
    latitude=0.67416,
    longitude=23.47314,
    marker="*",
    size=180,
)
SLIM_SITE = LandingSite(
    name="SLIM",
    latitude=-13.3160,
    longitude=25.2510,
    marker="o",
    size=90,
)
LANDING_SITES = (
    APOLLO_11_SITE,
    SLIM_SITE,
)
DATA_SOURCE_LABEL = "データ：ISAS/JAXA かぐや（SELENE）"
JAPANESE_FONT_CANDIDATES = (
    "Hiragino Sans",
    "Migu 1M",
    "PlemolJP Console NF",
)


def centered_longitude(longitude: float) -> float:
    return ((longitude + 180.0) % 360.0) - 180.0


def choose_stride(
    grid: LaltGrid,
    stride: int | None,
    lat_stride: int | None,
    lon_stride: int | None,
    max_cells: int | None,
) -> tuple[int, int]:
    if stride is not None:
        return max(1, stride), max(1, stride)

    if lat_stride is not None or lon_stride is not None:
        return max(1, lat_stride or 1), max(1, lon_stride or 1)

    if max_cells is None:
        return 1, 1

    total_cells = grid.grid.lat_count * grid.grid.lon_count
    if total_cells <= max_cells:
        return 1, 1

    scale = math.sqrt(total_cells / max_cells)
    stride_value = max(1, math.ceil(scale))
    return stride_value, stride_value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Plot SELENE LALT grid elevation from LALT_GGT_NUM.TAB")
    parser.add_argument("--tab", type=Path, default=Path("data/LALT_GGT_NUM.TAB"))
    parser.add_argument("--stride", type=int, default=None, help="Use the same stride for latitude and longitude")
    parser.add_argument("--lat-stride", type=int, default=None, help="Latitude stride applied only when --stride is unset")
    parser.add_argument("--lon-stride", type=int, default=None, help="Longitude stride applied only when --stride is unset")
    parser.add_argument(
        "--max-cells",
        type=int,
        default=1_000_000,
        help="Auto-select a square stride so the sampled grid stays under this many cells",
    )
    parser.add_argument("--cmap", default="terrain")
    parser.add_argument("--save", type=Path, default=None, help="Save the figure instead of only showing it")
    parser.add_argument("--no-show", action="store_true", help="Do not open a window")
    return parser


@lru_cache(maxsize=1)
def resolve_label_font():
    from matplotlib import font_manager as fm

    available_fonts = {font.name for font in fm.fontManager.ttflist}
    for font_name in JAPANESE_FONT_CANDIDATES:
        if font_name in available_fonts:
            return fm.FontProperties(family=font_name)
    return None


def plot_sample(sample: SampledGrid, cmap: str):
    import matplotlib.pyplot as plt
    import matplotlib.patheffects as pe

    label_font = resolve_label_font()
    centered_sample = sample.recenter_longitudes()
    fig, ax = plt.subplots(figsize=(12, 6), constrained_layout=True)
    image = ax.imshow(
        centered_sample.elevation_km,
        origin="upper",
        extent=CENTERED_EXTENT,
        cmap=cmap,
        aspect="auto",
    )
    ax.set_title("Moon Elevation (SELENE LALT)")
    ax.set_xlabel("Longitude [deg]")
    ax.set_ylabel("Latitude [deg]")
    colorbar = fig.colorbar(image, ax=ax)
    colorbar.set_label(f"Elevation [{ELEVATION_UNIT}]")

    for site in LANDING_SITES:
        ax.scatter(
            centered_longitude(site.longitude),
            site.latitude,
            marker=site.marker,
            s=site.size,
            c="white",
            edgecolors="black",
            linewidths=0.8,
            zorder=3,
        )

    for site in LANDING_SITES:
        ax.text(
            centered_longitude(site.longitude) + 2.0,
            site.latitude + 1.5,
            site.name,
            color="white",
            fontsize=10,
            zorder=4,
            fontproperties=label_font,
            path_effects=[pe.withStroke(linewidth=2.0, foreground="black")],
        )

    fig.text(
        0.01,
        0.01,
        DATA_SOURCE_LABEL,
        ha="left",
        va="bottom",
        color="dimgray",
        fontsize=9,
        fontproperties=label_font,
    )

    return fig, ax


def main() -> None:
    import matplotlib.pyplot as plt

    args = build_parser().parse_args()
    grid = LaltGrid(args.tab)
    lat_stride, lon_stride = choose_stride(grid, args.stride, args.lat_stride, args.lon_stride, args.max_cells)
    sample = grid.sample(lat_stride=lat_stride, lon_stride=lon_stride)

    print(
        "loaded",
        f"full={grid.grid.lat_count}x{grid.grid.lon_count}",
        f"sampled={sample.elevation_km.shape[0]}x{sample.elevation_km.shape[1]}",
        f"stride=({lat_stride},{lon_stride})",
    )

    fig, _ = plot_sample(sample, cmap=args.cmap)
    if args.save is not None:
        args.save.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(args.save, dpi=150)

    if not args.no_show:
        plt.show()


if __name__ == "__main__":
    main()
