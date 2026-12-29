from pathlib import Path
import numpy as np
from PIL import Image


def dump_around(name: str, x: int, y: int, r: int = 2) -> None:
    p = Path(name)
    if not p.exists():
        print(f"{name}: missing")
        return
    with Image.open(p) as im:
        w, h = im.size
        arr = np.asarray(im.convert("RGB"), dtype=np.uint8)
    print(f"\n--- {name} ({w}x{h}) around ({x}, {y}) ---")
    for yy in range(max(0, y - r), min(h, y + r + 1)):
        parts = []
        for xx in range(max(0, x - r), min(w, x + r + 1)):
            rgb = tuple(int(v) for v in arr[yy, xx])
            mark = "*" if (xx == x and yy == y) else " "
            parts.append(f"{mark}({xx},{yy}):{rgb}")
        print("  " + " ".join(parts))


if __name__ == "__main__":
    # Working port in new stitched area (534, 261) -> heights (1066, 522)
    for fn in ("map_regions.tga", "map_features.tga", "map_ground_types.tga"):
        dump_around(fn, 534, 261, r=1)
    dump_around("map_heights.tga", 1066, 522, r=2)

    # Sharjah candidate (567, 314) -> heights around (1132, 626) / (1134, 628)
    for fn in ("map_regions.tga", "map_features.tga", "map_ground_types.tga"):
        dump_around(fn, 567, 314, r=1)
    dump_around("map_heights.tga", 1134, 628, r=2)