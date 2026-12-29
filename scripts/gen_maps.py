import numpy as np
from PIL import Image
from scipy.ndimage import binary_closing, label

W_OUT, H_OUT = 1429, 945

MIN_LAND_GRAY = 6
MAX_LAND_GRAY = 138

HGT_WATER = np.array([0, 0, 255], dtype=np.uint8)
RIVER_RGB = np.array([129.0, 183.0, 219.0], dtype=np.float32)
RIVER_TOL = 22.0

# Exact allowed RGBs: water shades from reference + grayscale land in [6..138]
ALLOWED_HEIGHT_RGBS: set[tuple[int, int, int]] = {
    (0, 0, 234),
    (0, 0, 240),
    (0, 0, 245),
    (0, 0, 251),
    (0, 0, 255),
} | {(v, v, v) for v in range(MIN_LAND_GRAY, MAX_LAND_GRAY + 1)}


def validate_palette(
    img_arr: np.ndarray, allowed_rgbs: set[tuple[int, int, int]], name: str
) -> None:
    flat = img_arr.reshape(-1, 3)
    unique_rgbs = {tuple(int(x) for x in row) for row in np.unique(flat, axis=0)}
    invalid = unique_rgbs - allowed_rgbs
    if invalid:
        raise ValueError(f"{name} contains disallowed RGBs: {sorted(invalid)[:10]}")


def generate_heights_tga(
    src_path: str = "toScale.tiff",
    out_heights_path: str = "map_heights.tga",
    min_water_pixels: int = 80,
) -> None:
    src = Image.open(src_path).convert("RGB")
    resized = np.asarray(
        src.resize((W_OUT, H_OUT), resample=Image.Resampling.BILINEAR),
        dtype=np.float32,
    )
    r, g, b = resized[..., 0], resized[..., 1], resized[..., 2]

    # Exclude river pixels (~129, 183, 219) so rivers remain land
    near_river = np.max(np.abs(resized - RIVER_RGB), axis=-1) <= RIVER_TOL

    # Candidate ocean/sea pixels: blue channel higher than red and at least near green
    water_cand = ((b > r + 4.0) & (b >= g - 2.0)) & (~near_river)

    # Keep contiguous water bodies of sufficient size (drops thin river fragments/specks)
    labeled, n_comp = label(water_cand)
    is_water = np.zeros_like(water_cand, dtype=bool)
    if n_comp > 0:
        counts = np.bincount(labeled.ravel())
        valid_ids = np.where(counts[1:] >= min_water_pixels)[0] + 1
        is_water = np.isin(labeled, valid_ids)

    is_water = binary_closing(is_water, structure=np.ones((2, 2), dtype=bool))
    is_land = ~is_water

    # Brighter land pixel = higher terrain, mapped strictly into [6..138]
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    land_pixels = luma[is_land]
    if land_pixels.size > 0:
        p_lo, p_hi = np.percentile(land_pixels, [2.0, 99.5])
        norm_elev = np.clip((luma - p_lo) / max(p_hi - p_lo, 1e-6), 0.0, 1.0)
    else:
        norm_elev = np.zeros_like(luma)

    span = MAX_LAND_GRAY - MIN_LAND_GRAY
    land_gray = np.clip(
        np.rint(MIN_LAND_GRAY + norm_elev * span),
        MIN_LAND_GRAY,
        MAX_LAND_GRAY,
    ).astype(np.uint8)

    hgt_out = np.empty((H_OUT, W_OUT, 3), dtype=np.uint8)
    hgt_out[is_water] = HGT_WATER
    hgt_out[is_land] = np.stack(
        [land_gray[is_land], land_gray[is_land], land_gray[is_land]], axis=-1
    )

    validate_palette(hgt_out, ALLOWED_HEIGHT_RGBS, "map_heights")
    Image.fromarray(hgt_out, mode="RGB").save(
        out_heights_path, format="TGA", compression=None
    )

    print(
        f"Saved {out_heights_path} ({W_OUT}x{H_OUT}) | "
        f"Water px: {int(is_water.sum())} | Land px: {int(is_land.sum())}"
    )


if __name__ == "__main__":
    generate_heights_tga()