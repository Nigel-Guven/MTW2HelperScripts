from pathlib import Path

import numpy as np
from PIL import Image


TARGET_RGB = (225, 126, 17)


def find_feature_color(
    tga_path: Path,
    target_rgb: tuple[int, int, int] = TARGET_RGB,
    max_samples: int = 20,
) -> None:
    with Image.open(tga_path) as img:
        width, height = img.size
        arr = np.asarray(img.convert("RGB"), dtype=np.uint8)

    mask = (
        (arr[:, :, 0] == target_rgb[0])
        & (arr[:, :, 1] == target_rgb[1])
        & (arr[:, :, 2] == target_rgb[2])
    )
    ys, xs = np.nonzero(mask)
    count = int(xs.size)

    print(f"File: {tga_path} ({width}x{height}) | Target RGB: {target_rgb}")
    print(f"Matching pixels: {count}")

    if count == 0:
        return

    min_x, max_x = int(xs.min()), int(xs.max())
    min_y, max_y = int(ys.min()), int(ys.max())
    print(f"Bounding box (x, y): ({min_x}, {min_y}) to ({max_x}, {max_y})")

    coords = list(zip(xs.tolist(), ys.tolist()))
    print(f"First {min(count, max_samples)} coordinates (x, y): {coords[:max_samples]}")


if __name__ == "__main__":
    find_feature_color(Path("map_features.tga"), TARGET_RGB)