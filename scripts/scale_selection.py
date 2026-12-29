import numpy as np
from PIL import Image

IN_PATH = r"C:\Users\nigel\Downloads\map_heights.tga"
OUT_PATH = r"C:\Users\nigel\Downloads\map_heights_scaled_234x675.tga"
TARGET_HEIGHT = 675

with Image.open(IN_PATH) as img:
  rgb = img.convert("RGB")
  src_arr = np.asarray(rgb, dtype=np.uint8)

  # Exact set of RGB triplets present in this 200x577 selection
  allowed_rgbs = np.unique(src_arr.reshape(-1, 3), axis=0)
  allowed_set = {tuple(c.tolist()) for c in allowed_rgbs}

  h, w = src_arr.shape[:2]
  scale = TARGET_HEIGHT / h
  new_w = round(w * scale)  # 200 * (675 / 577) -> 234

  # Nearest-neighbor only samples existing pixels; no interpolation/blending
  scaled_img = rgb.resize((new_w, TARGET_HEIGHT), resample=Image.Resampling.NEAREST)
  out_arr = np.asarray(scaled_img, dtype=np.uint8)

  out_rgbs = np.unique(out_arr.reshape(-1, 3), axis=0)
  out_set = {tuple(c.tolist()) for c in out_rgbs}

  unexpected = out_set - allowed_set
  assert not unexpected, f"Unexpected RGBs introduced: {unexpected}"
  assert (0, 0, 0) not in out_set, "Output contains (0, 0, 0)"

  # Save uncompressed TGA for Medieval II compatibility
  Image.fromarray(out_arr, mode="RGB").save(OUT_PATH, format="TGA", compression=None)

print(f"Saved {new_w}x{TARGET_HEIGHT} to {OUT_PATH}")
print(f"Input unique RGBs: {len(allowed_set)} | Output unique RGBs: {len(out_set)}")