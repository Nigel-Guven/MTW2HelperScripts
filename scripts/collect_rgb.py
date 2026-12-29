from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image

# Point this to whichever map_ground_types.tga you want to inspect
TGA_PATH = Path("map_ground_types.tga")

# Optional: set to compare TGA_PATH against a reference (vanilla or working mod)
COMPARE_AGAINST: Path | None = None


def dump_rgb_values(tga_path: Path) -> Counter[tuple[int, int, int]]:
    if not tga_path.exists():
        raise FileNotFoundError(f"File not found: {tga_path}")

    with Image.open(tga_path) as im:
        size = im.size
        mode = im.mode
        arr = np.asarray(im.convert("RGB"), dtype=np.uint8)

    counts = Counter(map(tuple, arr.reshape(-1, 3).tolist()))

    print(f"File: {tga_path.resolve()}")
    print(f"Dimensions: {size[0]} x {size[1]} | Original mode: {mode}")
    print(f"Unique RGBs ({len(counts)}):\n")

    for rgb, count in sorted(counts.items(), key=lambda item: item[1], reverse=True):
        print(f"  {rgb[0]:3d}, {rgb[1]:3d}, {rgb[2]:3d}   ({count} px)")

    return counts


def compare_palettes(target_path: Path, ref_path: Path) -> None:
    target_counts = dump_rgb_values(target_path)
    print("\n" + "=" * 50 + "\n")
    ref_counts = dump_rgb_values(ref_path)

    target_set = set(target_counts.keys())
    ref_set = set(ref_counts.keys())

    only_in_target = sorted(target_set - ref_set)
    only_in_ref = sorted(ref_set - target_set)

    print("\n=== Palette Diff ===")
    print(f"In {target_path.name} ONLY ({len(only_in_target)}):")
    for rgb in only_in_target:
        print(f"  {rgb[0]:3d}, {rgb[1]:3d}, {rgb[2]:3d}   ({target_counts[rgb]} px)")

    print(f"\nIn {ref_path.name} ONLY ({len(only_in_ref)}):")
    for rgb in only_in_ref:
        print(f"  {rgb[0]:3d}, {rgb[1]:3d}, {rgb[2]:3d}   ({ref_counts[rgb]} px)")


if __name__ == "__main__":
    if COMPARE_AGAINST is not None:
        compare_palettes(TGA_PATH, COMPARE_AGAINST)
    else:
        dump_rgb_values(TGA_PATH)