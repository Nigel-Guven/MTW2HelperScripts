from pathlib import Path
import numpy as np
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
IN_PATH = BASE_DIR / "map_regions_crop.tga"
OUT_PATH = BASE_DIR / "map_regions_crop_117x337.tga"

TARGET_W, TARGET_H = 117, 337
WATER_RGB = (41, 140, 233)

VALID_RGBS = np.array(
    [
        [41, 140, 233],
        [242, 46, 46],
        [0, 124, 203],
        [140, 48, 48],
        [58, 177, 75],
        [43, 86, 40],
        [80, 85, 24],
        [108, 40, 40],
        [16, 96, 31],
        [163, 154, 49],
        [154, 201, 228],
        [104, 160, 104],
        [54, 89, 44],
        [20, 64, 97],
        [0, 128, 128],
        [72, 75, 228],
        [152, 18, 18],
        [56, 139, 23],
        [130, 205, 151],
        [52, 178, 138],
        [24, 68, 102],
        [80, 96, 81],
        [18, 142, 36],
        [255, 221, 187],
        [80, 104, 156],
        [224, 105, 73],
        [128, 128, 192],
        [102, 33, 85],
        [154, 104, 104],
        [202, 61, 17],
        [199, 31, 143],
        [247, 93, 93],
        [177, 58, 167],
        [0, 0, 0],
        [255, 255, 255],
    ],
    dtype=np.int32,
)


def snap_to_valid_rgbs(
    arr: np.ndarray, palette: np.ndarray, chunk_size: int = 50000
) -> np.ndarray:
  flat = arr.reshape(-1, 3).astype(np.int32)
  out = np.empty_like(flat)

  for i in range(0, len(flat), chunk_size):
    chunk = flat[i : i + chunk_size][:, None, :]
    dist2 = np.sum((chunk - palette[None, :, :]) ** 2, axis=2)
    out[i : i + chunk_size] = palette[np.argmin(dist2, axis=1)]

  return out.reshape(arr.shape).astype(np.uint8)


with Image.open(IN_PATH) as img:
  rgb = img.convert("RGB")
  assert rgb.size == (100, 288), f"Expected 100x288, got {rgb.size}"

  scaled = rgb.resize(
      (TARGET_W, TARGET_H), resample=Image.Resampling.NEAREST
  )
  snapped = snap_to_valid_rgbs(
      np.asarray(scaled, dtype=np.uint8), VALID_RGBS
  )

  # Preserve exact water RGB without any off-color drift
  src_water_scaled = (
      np.asarray(
          Image.fromarray(
              np.all(np.asarray(rgb, dtype=np.uint8) == WATER_RGB, axis=2).astype(
                  np.uint8
              )
              * 255,
              mode="L",
          ).resize((TARGET_W, TARGET_H), resample=Image.Resampling.NEAREST),
          dtype=np.uint8,
      )
      > 127
  )
  snapped[src_water_scaled] = WATER_RGB

  out_rgbs = np.unique(snapped.reshape(-1, 3), axis=0)
  allowed_set = {tuple(c.tolist()) for c in VALID_RGBS}
  out_set = {tuple(c.tolist()) for c in out_rgbs}
  assert out_set.issubset(
      allowed_set
  ), f"Unexpected RGBs found: {out_set - allowed_set}"

  Image.fromarray(snapped, mode="RGB").save(
      OUT_PATH, format="TGA", compression=None
  )

print(f"Saved {OUT_PATH} ({TARGET_W}x{TARGET_H})")
print(f"Unique RGBs in output: {len(out_set)} / {len(allowed_set)} allowed")