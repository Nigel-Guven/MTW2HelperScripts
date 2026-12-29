from PIL import Image


def fit_radar_pair(
    src1_path: str,
    src2_path: str,
    crop_left_ratio: float = 0.0,
    crop_right_ratio: float = 0.176,  # ~44/250 trimmed from right
) -> None:
    r1 = Image.open(src1_path).convert("RGB")
    w1, h1 = r1.size
    box1 = (
        int(w1 * crop_left_ratio),
        0,
        int(w1 * (1.0 - crop_right_ratio)),
        h1,
    )
    out1 = r1.crop(box1).resize((206, 125), resample=Image.Resampling.BILINEAR)
    out1.save("radar_map1.tga", format="TGA", compression=None)

    r2 = Image.open(src2_path).convert("RGB")
    w2, h2 = r2.size
    box2 = (
        int(w2 * crop_left_ratio),
        0,
        int(w2 * (1.0 - crop_right_ratio)),
        h2,
    )
    out2 = r2.crop(box2).resize((411, 250), resample=Image.Resampling.BILINEAR)
    out2.save("radar_map2.tga", format="TGA", compression=None)