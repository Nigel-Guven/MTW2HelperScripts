
import csv
from pathlib import Path


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).parent
CSV_FILE = BASE_DIR / "faction_configuration.csv"
CONFIG_DIR = BASE_DIR / "configurations"
OUTPUT_DIR = BASE_DIR / "output"

# Encoding fallback for Medieval II configuration files
ENCODINGS = ["utf-8-sig", "cp1252", "latin-1"]

# Template generation order
TEMPLATE_CONFIG = [
    {
        "name": "Royal Family",
        "file": "faction_royal_family_configuration.txt",
        "count": lambda faction: 1
    },
    {
        "name": "Military",
        "file": "faction_military_configuration.txt",
        "count": lambda faction: max(
            0, faction["SETTLEMENT_AMOUNT"] - 2
        )
    },
    {
        "name": "Navy",
        "file": "faction_navy_configuration.txt",
        "count": lambda faction: faction["NAVIES_AMOUNT"]
    },
    {
        "name": "Diplomat",
        "file": "faction_diplomat_configuration.txt",
        "count": lambda faction: faction["DIPLOMATS_AMOUNT"]
    },
    {
        "name": "Priest",
        "file": "faction_priest_configuration.txt",
        "count": lambda faction: faction["PRIESTS_AMOUNT"]
    },
    {
        "name": "Merchant",
        "file": "faction_merchant_configuration.txt",
        "count": lambda faction: faction["MERCHANTS_AMOUNT"]
    },
    {
        "name": "Spy",
        "file": "faction_spy_configuration.txt",
        "count": lambda faction: faction["SPY_AMOUNT"]
    },
    {
        "name": "Assassin",
        "file": "faction_assassin_configuration.txt",
        "count": lambda faction: faction["ASSASSIN_AMOUNT"]
    },
    {
        "name": "Family Tree",
        "file": "faction_family_tree.txt",
        "count": lambda faction: 1
    }
]


# ============================================================
# FILE READING
# ============================================================

def read_file(file_path):
    """Read a text file using supported encoding fallbacks."""

    for encoding in ENCODINGS:
        try:
            with open(file_path, "r", encoding=encoding) as file:
                content = file.read()

            print(f"  Loaded {file_path.name} ({encoding})")
            return content

        except UnicodeDecodeError:
            continue

    raise ValueError(f"Unable to decode file: {file_path}")


# ============================================================
# LOAD CSV
# ============================================================

def load_factions():
    """Load faction configurations from CSV."""

    if not CSV_FILE.exists():
        raise FileNotFoundError(f"Missing CSV: {CSV_FILE}")

    required_columns = [
        "FACTION",
        "SETTLEMENT_AMOUNT",
        "NAVIES_AMOUNT",
        "DIPLOMATS_AMOUNT",
        "PRIESTS_AMOUNT",
        "MERCHANTS_AMOUNT",
        "SPY_AMOUNT",
        "ASSASSIN_AMOUNT"
    ]

    factions = []

    with open(CSV_FILE, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError("CSV has no headers.")

        missing = [
            column for column in required_columns
            if column not in reader.fieldnames
        ]

        if missing:
            raise ValueError(
                f"Missing CSV columns: {', '.join(missing)}"
            )

        for row_number, row in enumerate(reader, start=2):

            faction_name = row["FACTION"].strip()

            if not faction_name:
                raise ValueError(
                    f"Missing faction name on CSV row {row_number}"
                )

            faction = {"FACTION": faction_name.lower()}

            for column in required_columns[1:]:
                try:
                    value = int(row[column].strip())
                except (ValueError, AttributeError):
                    raise ValueError(
                        f"Invalid value for {column} "
                        f"on CSV row {row_number}"
                    )

                if value < 0:
                    raise ValueError(
                        f"Negative value for {column} "
                        f"on CSV row {row_number}"
                    )

                faction[column] = value

            factions.append(faction)

    return factions


# ============================================================
# LOAD TEMPLATES
# ============================================================

def load_templates():
    """Load and validate all configuration templates."""

    templates = {}

    for config in TEMPLATE_CONFIG:

        template_path = CONFIG_DIR / config["file"]

        if not template_path.exists():
            raise FileNotFoundError(
                f"Missing template: {template_path}"
            )

        templates[config["file"]] = read_file(template_path)

    return templates


# ============================================================
# GENERATE FACTION FILES
# ============================================================

def generate_faction(faction, templates):
    """Generate a complete faction configuration file."""

    faction_name = faction["FACTION"]

    print(f"\nGenerating: {faction_name}")

    output_blocks = []
    summary = {}

    for config in TEMPLATE_CONFIG:

        template_name = config["file"]
        block_name = config["name"]

        count = config["count"](faction)
        template = templates[template_name]

        summary[block_name] = count

        if count == 0:
            print(f"  {block_name}: 0")
            continue

        print(f"  {block_name}: {count}")

        for _ in range(count):
            output_blocks.append(template.rstrip())

    # Join blocks with blank lines
    output_content = "\n\n".join(output_blocks) + "\n"

    # Output filename
    output_file = OUTPUT_DIR / f"{faction_name}.txt"

    with open(output_file, "w", encoding="utf-8", newline="\n") as file:
        file.write(output_content)

    total_blocks = sum(summary.values())

    print(f"  Total configuration blocks: {total_blocks}")
    print(f"  Saved: {output_file.name}")

    return summary


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 55)
    print("       MEDIEVAL II FACTION CONFIGURATION GENERATOR")
    print("=" * 55)

    try:
        # Validate and load everything before generating
        factions = load_factions()

        print(f"\nLoaded {len(factions)} factions.")

        templates = load_templates()

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        print("\n" + "=" * 55)
        print("GENERATING FACTION FILES")
        print("=" * 55)

        total_files = 0

        for faction in factions:
            generate_faction(faction, templates)
            total_files += 1

        print("\n" + "=" * 55)
        print("GENERATION COMPLETE")
        print("=" * 55)
        print(f"Factions generated: {total_files}")
        print(f"Output directory: {OUTPUT_DIR}")

    except (FileNotFoundError, ValueError, OSError) as error:
        print(f"\nERROR: {error}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
