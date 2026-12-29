import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

# Hypsometric color stops: (height_value, (R, G, B))
LAND_COLOR_STOPS = [
    (0.0,   (58.0,  112.0, 62.0)),   # Low coastal green
    (14.0,  (88.0,  142.0, 74.0)),   # Plains green
    (30.0,  (154.0, 168.0, 92.0)),   # Steppe / grassland olive-tan
    (52.0,  (186.0, 152.0, 94.0)),   # Uplands / ochre
    (82.0,  (156.0, 96.0,  68.0)),   # Mountains / warm terracotta-brown
    (118.0, (124.0, 82.0,  66.0)),   # High ridge / dark reddish-brown
    (145.0, (158.0, 150.0, 146.0)),  # Alpine rock
    (168.0, (232.0, 236.0, 240.0)),  # Snow peaks
]

COAST_WATER_RGB = np.array([104.0, 172.0, 216.0], dtype=np.float32)
DEEP_WATER_RGB = np.array([32.0, 74.0, 122.0], dtype=np.float32)


def interpolate_land_colors(elev: np.ndarray) -> np.ndarray:
    h_keys = np.array([s[0] for s in LAND_COLOR_STOPS], dtype=np.float32)
    c_vals = np.array([s[1] for s in LAND_COLOR_STOPS], dtype=np.float32)

    out = np.empty((*elev.shape, 3), dtype=np.float32)
    for ch in range(3):
        out[..., ch] = np.interp(elev, h_keys, c_vals[:, ch])
    return out


def build_realistic_radars(
    heights_path: str = "map_heights.tga",
    out_preview: str = "radar_colored_1255x675.png",
    out_r1: str = "radar_map1.tga",
    out_r2: str = "radar_map2.tga",
    size_r1: tuple[int, int] = (294, 125),
    size_r2: tuple[int, int] = (589, 250),
    coast_falloff_px: float = 14.0,
) -> None:
    hgt = np.asarray(Image.open(heights_path).convert("RGB"), dtype=np.float32)
    r, g, b = hgt[..., 0], hgt[..., 1], hgt[..., 2]

    # Matches your dump's water values: (0,0,255), (0,0,252), (0,0,251), (0,0,249), etc.
    is_water = (r < 5.0) & (g < 5.0) & (b >= 200.0)
    is_land = ~is_water

    # Use R channel as elevation (0..168); fill water pixels with 0 for clean slope math
    elev = np.where(is_land, r, 0.0)

    # 1. Colorize land by elevation + subtle NW-SE hillshade
    land_rgb = interpolate_land_colors(elev)
    gy, gx = np.gradient(elev)
    hillshade = np.clip((-gx - gy) * 1.4, -28.0, 28.0)
    land_rgb = np.clip(land_rgb + hillshade[..., None], 0.0, 255.0)

    # 2. Colorize water with lighter coastal blue fading into deeper ocean blue
    dist_from_land = distance_transform_edt(is_water)
    coast_blend = np.exp(-dist_from_land / coast_falloff_px)[..., None]
    water_rgb = coast_blend * COAST_WATER_RGB + (1.0 - coast_blend) * DEEP_WATER_RGB

    # Combine into full 1255 x 675 map
    colored_full = np.where(is_water[..., None], water_rgb, land_rgb).astype(np.uint8)
    full_img = Image.fromarray(colored_full, mode="RGB")

    # Save full-res preview so you can inspect/edit colors before/after scaling
    full_img.save(out_preview)

    # Downscale to radar_map1 and radar_map2 (uncompressed TGA)
    full_img.resize(size_r1, resample=Image.Resampling.LANCZOS).save(
        out_r1, format="TGA", compression=None
    )
    full_img.resize(size_r2, resample=Image.Resampling.LANCZOS).save(
        out_r2, format="TGA", compression=None
    )
    print(f"Saved {out_preview}, {out_r1} {size_r1}, and {out_r2} {size_r2}.")


if __name__ == "__main__":
    build_realistic_radars()