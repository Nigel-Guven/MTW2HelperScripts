import numpy as np
from PIL import Image, ImageFilter

COMBINED_IN = r"C:\Users\nigel\Downloads\map_heights_kgcm.tga"
COMBINED_OUT = r"C:\Users\nigel\Downloads\stitched_seam_fixed.tga"

SEAM_X = 1021  # x-coordinate where the right-hand map starts
HALF_WIDTH = 8  # pixels to smooth on each side of SEAM_X
PROTECT_WATER = True  # keep exact (0, 0, 255) water pixels locked


def build_seam_mask(height: int, width: int, seam_x: int, half_w: int) -> np.ndarray:
  mask = np.zeros((height, width), dtype=bool)
  left = max(0, seam_x - half_w)
  right = min(width, seam_x + half_w)
  mask[:, left:right] = True
  return mask


def snap_to_allowed(arr: np.ndarray, allowed: np.ndarray, chunk_size: int = 50000) -> np.ndarray:
  flat = arr.reshape(-1, 3).astype(np.int32)
  pal = allowed.astype(np.int32)
  out = np.empty_like(flat)

  for i in range(0, len(flat), chunk_size):
    chunk = flat[i : i + chunk_size][:, None, :]
    dist2 = np.sum((chunk - pal[None, :, :]) ** 2, axis=2)
    out[i : i + chunk_size] = pal[np.argmin(dist2, axis=1)]

  return out.reshape(arr.shape).astype(np.uint8)


with Image.open(COMBINED_IN) as img:
  rgb = img.convert("RGB")
  orig_arr = np.asarray(rgb, dtype=np.uint8)
  h, w, _ = orig_arr.shape

  # Restrict allowed colors to those present in the stitched image
  allowed_rgbs = np.unique(orig_arr.reshape(-1, 3), axis=0)

  # Soften only a thin band across the seam
  blurred = rgb.filter(ImageFilter.GaussianBlur(radius=2.5))
  blurred_arr = np.asarray(blurred, dtype=np.uint8)

  seam_mask = build_seam_mask(h, w, SEAM_X, HALF_WIDTH)
  if PROTECT_WATER:
    is_water = (orig_arr[:, :, 0] == 0) & (orig_arr[:, :, 1] == 0) & (orig_arr[:, :, 2] == 255)
    seam_mask = seam_mask & (~is_water)

  merged = orig_arr.copy()
  merged[seam_mask] = blurred_arr[seam_mask]

  # Snap smoothed pixels back to allowed RGBs so no alien colors remain
  snapped = snap_to_allowed(merged, allowed_rgbs)
  if PROTECT_WATER:
    is_water = (orig_arr[:, :, 0] == 0) & (orig_arr[:, :, 1] == 0) & (orig_arr[:, :, 2] == 255)
    snapped[is_water] = [0, 0, 255]

  Image.fromarray(snapped, mode="RGB").save(COMBINED_OUT, format="TGA", compression=None)

print(f"Saved {COMBINED_OUT} ({w}x{h}) with seam smoothed around x={SEAM_X} +- {HALF_WIDTH}px")