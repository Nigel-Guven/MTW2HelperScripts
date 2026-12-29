from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image

TGA_PATH = "map_features.tga"

ALLOWED_COLORS = {
    (0, 0, 0): "Background / None",
    (0, 0, 255): "River",
    (255, 255, 255): "River Start Point",
    (0, 255, 255): "Crossing Point",
    (255, 0, 0): "Volcano",
}


def validate_map_features(tga_path: str) -> bool:
    path = Path(tga_path)
    if not path.exists():
        raise FileNotFoundError(f"Missing {tga_path}")

    with Image.open(path) as im:
        size = im.size
        mode = im.mode
        arr = np.asarray(im.convert("RGB"), dtype=np.uint8)

    pixel_counts = Counter(map(tuple, arr.reshape(-1, 3).tolist()))
    unexpected = sorted(
        [(rgb, count) for rgb, count in pixel_counts.items() if rgb not in ALLOWED_COLORS],
        key=lambda item: item[1],
    )

    print(f"File: {tga_path} ({size[0]}x{size[1]}, source mode={mode})")
    print(f"Unique RGBs found: {len(pixel_counts)}\n")

    print("Allowed color counts:")
    for rgb, label in ALLOWED_COLORS.items():
        print(f"  RGB {str(rgb):16s} [{label:18s}]: {pixel_counts.get(rgb, 0)} pixel(s)")

    if unexpected:
        print(f"\n[FAIL] Unexpected RGBs found ({len(unexpected)}):")
        for rgb, count in unexpected:
            print(f"  RGB {str(rgb):16s}: {count} pixel(s)")
        return False

    print("\n[PASS] map_features.tga only contains allowed RGB colors.")
    return True


if __name__ == "__main__":
    validate_map_features(TGA_PATH)