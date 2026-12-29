from pathlib import Path
from PIL import Image

script_dir = Path(__file__).resolve().parent
input_path = script_dir / "map_regions.tga"
output_path = script_dir / "points_map.tga"

with Image.open(input_path) as img:
    has_alpha = "A" in img.getbands()
    rgb_img = img.convert("RGB")
    alpha_channel = img.getchannel("A") if has_alpha else None

    pixels = list(rgb_img.getdata())
    updated_pixels = [
        (0, 0, 0) if pixel == (0, 0, 0) else (255, 255, 255)
        for pixel in pixels
    ]

    result_rgb = Image.new("RGB", rgb_img.size)
    result_rgb.putdata(updated_pixels)

    if has_alpha and alpha_channel is not None:
        r, g, b = result_rgb.split()
        final_img = Image.merge("RGBA", (r, g, b, alpha_channel))
    else:
        final_img = result_rgb

    final_img.save(output_path, format="TGA")