from pathlib import Path
import shutil
import numpy as np
from PIL import Image

TARGET_GT = Path(
    r"F:\SteamLibrary\steamapps\common\Medieval II Total War\mods\RandomStartTW\data\world\maps\base\map_ground_types.tga"
)
BACKUP_GT = TARGET_GT.with_suffix(".tga.bak")

REMAP_RULES: dict[tuple[int, int, int], tuple[int, int, int]] = {
    (64, 0, 0): (128, 0, 0),
    (64, 64, 64): (0, 0, 0),
}


def replace_ground_rgb(path: Path, backup_path: Path, rules: dict[tuple[int, int, int], tuple[int, int, int]]) -> None:
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    if not backup_path.exists():
        shutil.copy2(path, backup_path)
        print(f"Backed up original to {backup_path}")

    with Image.open(path) as im:
        arr = np.asarray(im.convert("RGB"), dtype=np.uint8).copy()

    for src_rgb, dst_rgb in rules.items():
        mask = (
            (arr[:, :, 0] == src_rgb[0])
            & (arr[:, :, 1] == src_rgb[1])
            & (arr[:, :, 2] == src_rgb[2])
        )
        count = int(np.count_nonzero(mask))
        arr[mask] = dst_rgb
        print(f"Replaced {src_rgb} -> {dst_rgb}: {count} pixel(s)")

    out_im = Image.fromarray(arr, mode="RGB")
    out_im.save(path, format="TGA", compression=None)
    print(f"Saved uncompressed 24-bit TGA to {path}")


if __name__ == "__main__":
    replace_ground_rgb(TARGET_GT, BACKUP_GT, REMAP_RULES)