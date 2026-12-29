import numpy as np
from PIL import Image

src = Image.open("toscale.tga").convert("RGB")
arr = np.array(src)

# 1. Classify BEFORE scaling
is_sea = (arr[:, :, 0] == 0) & (arr[:, :, 1] == 0) & (arr[:, :, 2] == 255)

classified = np.empty_like(arr)
classified[:] = (80, 170, 221)       # Land (not 0, 0, 255)
classified[is_sea] = (41, 140, 233)   # (0, 0, 255)

# 2. Scale down to 137x337 using nearest-neighbor
img_classified = Image.fromarray(classified, mode="RGB")
scaled = img_classified.resize((137, 337), Image.Resampling.NEAREST)

scaled.save("toscale_scaled.tga")