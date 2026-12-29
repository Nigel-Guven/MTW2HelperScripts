import numpy as np
from PIL import Image

IN_PATH = r".\map_crop.tga"
OUT_PATH = r".\ground_types_scaled_234x675.tga"
TARGET_HEIGHT = 675

VALID_RGBS = np.array(
    [
        [0, 0, 0],
        [128, 128, 64],
        [196, 0, 0],
        [0, 64, 0],
        [64, 64, 64],
        [98, 65, 65],
        [0, 128, 0],
        [96, 160, 64],
        [0, 128, 128],
        [64, 0, 0],
        [196, 128, 128],
        [0, 255, 128],
        [255, 255, 255],
        [101, 124, 0],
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
  h, w = rgb.size[1], rgb.size[0]
  scale = TARGET_HEIGHT / h
  new_w = round(w * scale)  # 200 * (675 / 577) -> 234

  scaled = rgb.resize((new_w, TARGET_HEIGHT), resample=Image.Resampling.NEAREST)
  snapped_arr = snap_to_valid_rgbs(
      np.asarray(scaled, dtype=np.uint8), VALID_RGBS
  )

  # Hard assertion: every output RGB must be one of the 14 allowed colors
  out_rgbs = np.unique(snapped_arr.reshape(-1, 3), axis=0)
  allowed_set = {tuple(c.tolist()) for c in VALID_RGBS}
  out_set = {tuple(c.tolist()) for c in out_rgbs}
  assert out_set.issubset(allowed_set), (
      f"Invalid RGBs found: {out_set - allowed_set}"
  )

  Image.fromarray(snapped_arr, mode="RGB").save(
      OUT_PATH, format="TGA", compression=None
  )

print(f"Saved {new_w}x{TARGET_HEIGHT} to {OUT_PATH}")
print("Output unique RGBs count:", len(out_set))
for c in out_rgbs:
  cnt = int(np.all(snapped_arr == c, axis=2).sum())
  print(f"  {c[0]:3d}, {c[1]:3d}, {c[2]:3d}   ({cnt} px)")