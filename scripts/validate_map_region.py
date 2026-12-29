from collections import Counter
from pathlib import Path
import re
import numpy as np
from PIL import Image

DESCR_REGIONS_PATH = "descr_regions.txt"
TGA_PATH = "map_regions.tga"

SPECIAL_COLORS = {
    (0, 0, 0): "Settlement",
    (255, 255, 255): "City",
    (41, 140, 233): "Water",
}

RGB_LINE_RE = re.compile(r"^\s*(\d{1,3})\s+(\d{1,3})\s+(\d{1,3})\s*$")


def parse_descr_regions_rgbs(path: str) -> tuple[set[tuple[int, int, int]], list[tuple[str, tuple[int, int, int]]]]:
    """Extracts all region RGB tuples from descr_regions.txt and tracks duplicates."""
    rgb_set: set[tuple[int, int, int]] = set()
    duplicates: list[tuple[str, tuple[int, int, int]]] = []
    current_region = "<unknown>"

    with open(path, mode="r", encoding="utf-8-sig", errors="replace") as f:
        for line_num, raw_line in enumerate(f, start=1):
            stripped = raw_line.strip()
            if not stripped or stripped.startswith(";"):
                continue

            # Region header lines end with _Province (or non-indented region names)
            if not raw_line[0].isspace() and stripped.endswith("_Province"):
                current_region = stripped
                continue

            match = RGB_LINE_RE.match(raw_line)
            if match:
                rgb = tuple(int(g) for g in match.groups())
                if rgb in rgb_set:
                    duplicates.append((f"{current_region} (line {line_num})", rgb))
                else:
                    rgb_set.add(rgb)

    return rgb_set, duplicates


def audit_map_against_descr_regions(descr_path: str, tga_path: str) -> None:
    if not Path(descr_path).exists():
        raise FileNotFoundError(f"Missing {descr_path}")
    if not Path(tga_path).exists():
        raise FileNotFoundError(f"Missing {tga_path}")

    descr_rgbs, duplicates = parse_descr_regions_rgbs(descr_path)
    allowed_rgbs = descr_rgbs | set(SPECIAL_COLORS.keys())

    img = Image.open(tga_path).convert("RGB")
    arr = np.asarray(img, dtype=np.uint8)
    pixel_counts = Counter(map(tuple, arr.reshape(-1, 3).tolist()))
    tga_rgbs = set(pixel_counts.keys())

    unexpected_in_tga = sorted(
        [(rgb, pixel_counts[rgb]) for rgb in (tga_rgbs - allowed_rgbs)],
        key=lambda item: item[1],
    )
    missing_from_tga = sorted(descr_rgbs - tga_rgbs)

    print(f"Image: {tga_path} ({img.width}x{img.height})")
    print(f"Unique RGBs in descr_regions.txt: {len(descr_rgbs)}")
    print(f"Special RGBs allowed: {len(SPECIAL_COLORS)}")
    print(f"Total allowed RGBs: {len(allowed_rgbs)}")
    print(f"Unique RGBs found in {tga_path}: {len(tga_rgbs)}")

    if duplicates:
        print(f"\n[WARNING] Duplicate RGBs in {descr_path} ({len(duplicates)}):")
        for loc, rgb in duplicates:
            print(f"  - RGB {rgb} at {loc}")

    if unexpected_in_tga:
        print(f"\n[FAIL] Unexpected RGBs in {tga_path} ({len(unexpected_in_tga)}):")
        for rgb, count in unexpected_in_tga:
            print(f"  - RGB {rgb}: {count} pixel(s)")
    else:
        print(f"\n[PASS] No unexpected RGBs in {tga_path}.")

    if missing_from_tga:
        print(f"\n[INFO] RGBs in {descr_path} with 0 pixels on {tga_path} ({len(missing_from_tga)}):")
        for rgb in missing_from_tga:
            print(f"  - RGB {rgb}")
    else:
        print(f"[PASS] Every RGB in {descr_path} appears on {tga_path}.")


if __name__ == "__main__":
    audit_map_against_descr_regions(DESCR_REGIONS_PATH, TGA_PATH)