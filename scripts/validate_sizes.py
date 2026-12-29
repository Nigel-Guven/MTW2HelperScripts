from pathlib import Path
from PIL import Image

MAP_DIR = Path(".")  # Change to your data/world/maps/base path if running elsewhere
TGA_FILES = [
    "map_regions.tga",
    "map_ground_types.tga",
    "map_heights.tga",
    "map_features.tga",
    "map_climates.tga",
]

for name in TGA_FILES:
    path = MAP_DIR / name
    if path.exists():
        with Image.open(path) as im:
            print(f"{name:22s} -> {im.size[0]} x {im.size[1]} (mode={im.mode})")
    else:
        print(f"{name:22s} -> [missing]")