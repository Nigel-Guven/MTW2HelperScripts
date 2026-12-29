from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image

GROUND_TYPES_PATH = "map_ground_types.tga"
REGIONS_PATH = "map_regions.tga"  # Optional: set to None to skip water/land cross-check

VALID_GROUND_TYPES = {
    (0, 128, 0): "Fertile Low",
    (0, 255, 0): "Fertile Medium",
    (128, 255, 128): "Fertile High",
    (0, 64, 0): "Wilderness",
    (128, 128, 128): "Mountains High",
    (192, 192, 192): "Mountains Low",
    (128, 64, 0): "Hills",
    (0, 128, 128): "Forest Dense",
    (0, 255, 255): "Forest Open",
    (128, 0, 128): "Swamp",
    (64, 0, 0): "Ocean",
    (128, 0, 0): "Sea Deep",
    (255, 0, 0): "Sea Shallow",
    (255, 255, 255): "Beach",
    (255, 255, 0): "Desert",
    (0, 0, 0): "Impassable Land",
    (0, 0, 128): "Impassable Sea",
}

SEA_GROUND_RGBS = {
    (64, 0, 0),    # Ocean
    (128, 0, 0),   # Sea Deep
    (255, 0, 0),   # Sea Shallow
    (0, 0, 128),   # Impassable Sea
}

REGIONS_WATER_RGB = (41, 140, 23)


def validate_map_ground_types(gt_path: str, regions_path: str | None = None) -> bool:
    path = Path(gt_path)
    if not path.exists():
        raise FileNotFoundError(f"Missing {gt_path}")

    with Image.open(path) as im:
        size = im.size
        mode = im.mode
        gt_arr = np.asarray(im.convert("RGB"), dtype=np.uint8)

    pixel_counts = Counter(map(tuple, gt_arr.reshape(-1, 3).tolist()))
    unexpected = sorted(
        [(rgb, count) for rgb, count in pixel_counts.items() if rgb not in VALID_GROUND_TYPES],
        key=lambda item: item[1],
    )

    print(f"File: {gt_path} ({size[0]}x{size[1]}, source mode={mode})")
    print(f"Unique RGBs found: {len(pixel_counts)}\n")

    print("Present ground types:")
    for rgb, count in sorted(pixel_counts.items(), key=lambda x: x[1], reverse=True):
        label = VALID_GROUND_TYPES.get(rgb, "UNKNOWN / INVALID")
        print(f"  RGB {str(rgb):16s} [{label:18s}]: {count} pixel(s)")

    passed = True

    if mode != "RGB":
        print(f"\n[WARNING] Source image mode is {mode} (should be 24-bit RGB without alpha).")

    if unexpected:
        passed = False
        print(f"\n[FAIL] Unrecognised ground type RGBs ({len(unexpected)}):")
        for rgb, count in unexpected:
            print(f"  RGB {str(rgb):16s}: {count} pixel(s)")
    else:
        print("\n[PASS] All RGB values match valid M2TW ground types.")

    # Optional cross-check against map_regions.tga water vs land
    if regions_path and Path(regions_path).exists():
        with Image.open(regions_path) as reg_im:
            reg_size = reg_im.size
            reg_arr = np.asarray(reg_im.convert("RGB"), dtype=np.uint8)

        if reg_size != size:
            passed = False
            print(f"\n[FAIL] Dimension mismatch: {gt_path} is {size}, {regions_path} is {reg_size}.")
        else:
            reg_is_water = np.all(reg_arr == REGIONS_WATER_RGB, axis=-1)
            gt_is_sea = np.zeros(gt_arr.shape[:2], dtype=bool)
            for sea_rgb in SEA_GROUND_RGBS:
                gt_is_sea |= np.all(gt_arr == sea_rgb, axis=-1)

            water_on_land = int(np.count_nonzero(reg_is_water & ~gt_is_sea))
            land_on_sea = int(np.count_nonzero(~reg_is_water & gt_is_sea))

            print(f"\nCross-check vs {regions_path}:")
            print(f"  Water in map_regions over Land ground type: {water_on_land} pixel(s)")
            print(f"  Land in map_regions over Sea ground type  : {land_on_sea} pixel(s)")

    return passed


if __name__ == "__main__":
    validate_map_ground_types(GROUND_TYPES_PATH, REGIONS_PATH)