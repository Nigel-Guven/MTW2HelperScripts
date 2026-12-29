import csv
import random
import shutil
from pathlib import Path

REGIONS_CSV = Path("descr_regions.csv")
OUTPUT_FILE = Path("descr_win_conditions.txt")
BACKUP_FILE = Path("descr_win_conditions.bak")

REGIONS_PER_FACTION = 5
LONG_CAMPAIGN_REGIONS = 60
SHORT_CAMPAIGN_REGIONS = 30

# Set to an integer (e.g. 42) for reproducible runs, or None for fresh randomness each run
SEED = None

# Optional: set True to avoid picking provinces whose FACTION matches the target faction
EXCLUDE_OWN_STARTING_PROVINCES = False

# All factions grouped by culture
CULTURE_TO_FACTIONS = {
    "mesoamerican": [
        "aztecs", "apachean", "mayans", "chichimeca", "tarascans", "tlaxcalans",
    ],
    "northern_european": [
        "england", "france", "hre", "scotland", "denmark", "norway",
        "ireland", "wales", "jerusalem", "antioch", "teutonic_order", "edessa",
    ],
    "middle_eastern": [
        "moors", "turks", "egypt", "mongols", "tuareg", "damascus",
        "azumi", "ismailites", "uyunids",
    ],
    "eastern_european": [
        "russia", "poland", "hungary", "timurids", "lithuania", "novgorod",
    ],
    "greek": [
        "byzantium", "cilicia", "trebizond", "georgia",
    ],
    "southern_european": [
        "venice", "spain", "sicily", "milan", "portugal", "papal_states",
        "naples", "genoa", "savoy",
    ],
    "asian": [
        "manchuria", "ming", "korea", "vietnam", "burma", "japan",
    ],
    "dzungar": [
        "dzungaria",
    ],
    "indian": [
        "india",
    ],
    "malian": [
        "mali",
    ],
    "zimbabwe": [
        "zimbabwe",
    ],
}

ALL_FACTIONS = [
    faction
    for factions in CULTURE_TO_FACTIONS.values()
    for faction in factions
]

# Optional slave entry appended at the end of descr_win_conditions.txt
INCLUDE_SLAVE_BLOCK = True
SLAVE_HOLD_REGIONS = ["Roman_Province", "Tenochtitlan_Province"]
SLAVE_LONG_REGIONS = 250
SLAVE_SHORT_REGIONS = 300


def _normalize_col_key(key: str) -> str:
    return "".join(ch for ch in (key or "").strip().lower() if ch.isalnum())


def load_regions(csv_path: Path) -> tuple[list[str], dict[str, set[str]]]:
    """
    Load PROVINCE_NAME values and optional FACTION owners from descr_regions.csv.
    Returns:
      regions: ordered unique list of province names
      owned_by_faction: dict[faction_lower, set[province_name]]
    """
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel

        reader = csv.reader(f, dialect)
        rows = [r for r in reader if any(cell.strip() for cell in r)]

    if not rows:
        return [], {}

    first_row = [c.strip() for c in rows[0]]
    col_map = {_normalize_col_key(c): idx for idx, c in enumerate(first_row)}
    header_keys = {"provincename", "regionname", "region", "province", "name"}
    matched_key = next((k for k in header_keys if k in col_map), None)

    if matched_key is not None:
        region_idx = col_map[matched_key]
        faction_idx = col_map.get("faction")
        data_rows = rows[1:]
    else:
        region_idx = 0
        faction_idx = 2 if len(first_row) > 2 else None
        data_rows = rows

    regions = []
    seen = set()
    owned_by_faction: dict[str, set[str]] = {}

    for row in data_rows:
        if region_idx >= len(row):
            continue
        province = row[region_idx].strip()
        if not province or province.startswith(";"): 
            continue
        if province not in seen:
            seen.add(province)
            regions.append(province)
        if faction_idx is not None and faction_idx < len(row):
            owner = row[faction_idx].strip().lower()
            if owner:
                owned_by_faction.setdefault(owner, set()).add(province)

    return regions, owned_by_faction


def generate_win_conditions(
    regions_csv: Path = REGIONS_CSV,
    output_path: Path = OUTPUT_FILE,
    backup_path: Path = BACKUP_FILE,
    seed: int | None = SEED,
):
    if not regions_csv.exists():
        raise FileNotFoundError(f"Could not find {regions_csv.resolve()}")

    regions, owned_by_faction = load_regions(regions_csv)
    if len(regions) < REGIONS_PER_FACTION:
        raise ValueError(
            f"Need at least {REGIONS_PER_FACTION} unique provinces in {regions_csv.resolve()}, "
            f"found {len(regions)}."
        )

    if output_path.exists() and not backup_path.exists():
        shutil.copy2(output_path, backup_path)

    rng = random.Random(seed)
    blocks = []

    for faction in ALL_FACTIONS:
        pool = regions
        if EXCLUDE_OWN_STARTING_PROVINCES:
            owned = owned_by_faction.get(faction.lower(), set())
            filtered = [r for r in regions if r not in owned]
            if len(filtered) >= REGIONS_PER_FACTION:
                pool = filtered

        chosen_regions = rng.sample(pool, REGIONS_PER_FACTION)
        regions_str = " ".join(chosen_regions)
        block = (
            f"{faction}\r\n"
            f"hold_regions {regions_str}\r\n"
            f"take_regions {LONG_CAMPAIGN_REGIONS}\r\n"
            f"short_campaign hold_regions\r\n"
            f"take_regions {SHORT_CAMPAIGN_REGIONS}\r\n"
        )
        blocks.append(block)

    if INCLUDE_SLAVE_BLOCK:
        valid_slave_regions = [r for r in SLAVE_HOLD_REGIONS if r in regions] or rng.sample(regions, 2)
        slave_block = (
            f"slave\r\n"
            f"hold_regions {' '.join(valid_slave_regions)}\r\n"
            f"take_regions {SLAVE_LONG_REGIONS}\r\n"
            f"short_campaign hold_regions\r\n"
            f"take_regions {SLAVE_SHORT_REGIONS}\r\n"
        )
        blocks.append(slave_block)

    content = "\r\n".join(blocks)
    with output_path.open("w", encoding="utf-8", newline="") as f:
        f.write(content)

    print(f"Loaded {len(regions)} provinces from {regions_csv.resolve()}")
    print(f"Generated win conditions for {len(ALL_FACTIONS)} factions -> {output_path.resolve()}")
    if output_path.exists() and backup_path.exists():
        print(f"Backup preserved at: {backup_path.resolve()}")


if __name__ == "__main__":
    generate_win_conditions()