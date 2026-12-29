import csv
import random
import shutil
from collections import Counter
from pathlib import Path

TRAITS_CSV = Path("traits.csv")
DESCR_STRAT = Path("descr_strat.txt")
BACKUP_PATH = Path("descr_strat.bak")

MIN_TRAITS = 2
MAX_TRAITS = 4

PRESERVED_TITLES = {
    "Factionleader",
    "Factionheir",
    "IAmPope",
    "IAmPrincess",
}

# Set to an integer (e.g. 42) for reproducible runs, or None for fresh randomness each run
SEED = None


def normalize_char_type(raw_type: str) -> str:
    """Normalize character type strings from descr_strat and traits.csv."""
    cleaned = " ".join(raw_type.strip().lower().replace("_", " ").split())
    if cleaned in ("named character", "family"):
        return "named character"
    return cleaned


def _normalize_col_key(key: str) -> str:
    return "".join(ch for ch in (key or "").strip().lower() if ch.isalnum())


def load_traits(csv_path: Path):
    """
    Load traits from CSV with columns:
      Trait Name, Level, Character, AntiTraits
    Also supports headerless CSVs starting directly with trait rows,
    and flexible column header casing/spacing.
    """
    traits_by_name = {}
    bidirectional_anti = {}
    csv_char_types = Counter()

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
        return traits_by_name, bidirectional_anti, csv_char_types

    first_row = [c.strip() for c in rows[0]]
    col_map = {_normalize_col_key(c): idx for idx, c in enumerate(first_row)}

    has_header = (
        "traitname" in col_map
        or ("trait" in col_map and "level" in col_map)
        or (len(first_row) >= 2 and not first_row[1].isdigit() and _normalize_col_key(first_row[1]) == "level")
    )

    if has_header:
        name_idx = col_map.get("traitname", col_map.get("trait", 0))
        level_idx = col_map.get("level", 1)
        char_idx = col_map.get("character", col_map.get("characters", 2))
        anti_idx = col_map.get("antitraits", col_map.get("antitrait", 3))
        data_rows = rows[1:]
    else:
        name_idx, level_idx, char_idx, anti_idx = 0, 1, 2, 3
        data_rows = rows

    for row in data_rows:
        name = row[name_idx].strip() if name_idx < len(row) else ""
        level = row[level_idx].strip() if level_idx < len(row) else ""
        char_col = row[char_idx].strip() if char_idx < len(row) else ""
        anti_col = row[anti_idx].strip() if anti_idx < len(row) else ""

        if not name or not level:
            continue

        char_types = {
            normalize_char_type(c)
            for c in char_col.split(",")
            if c.strip()
        }
        anti_traits = {
            a.strip()
            for a in anti_col.split(",")
            if a.strip()
        }

        for ct in char_types:
            csv_char_types[ct] += 1

        if name not in traits_by_name:
            traits_by_name[name] = {
                "levels": [],
                "char_types": set(),
                "anti_traits": set(),
            }

        if level not in traits_by_name[name]["levels"]:
            traits_by_name[name]["levels"].append(level)
        traits_by_name[name]["char_types"].update(char_types)
        traits_by_name[name]["anti_traits"].update(anti_traits)

        bidirectional_anti.setdefault(name, set()).update(anti_traits)
        for anti in anti_traits:
            bidirectional_anti.setdefault(anti, set()).add(name)

    return traits_by_name, bidirectional_anti, csv_char_types


def parse_existing_traits(traits_line: str) -> list[tuple[str, str]]:
    """Parse 'traits Factionleader 1, GoodCommander 3' into [('Factionleader', '1'), ...]."""
    cleaned = traits_line.replace("\\r", "").replace("\\n", "").strip()
    body = cleaned[len("traits"):].strip()
    if not body:
        return []
    result = []
    for entry in body.split(","):
        parts = entry.strip().split()
        if len(parts) >= 2:
            result.append((parts[0], parts[1]))
    return result


def format_traits_line(traits: list[tuple[str, str]], line_ending: str) -> str:
    formatted = ", ".join(f"{name} {level}" for name, level in traits)
    return f"traits {formatted}{line_ending}"


def pick_traits_for_character(
    char_type: str,
    existing_traits: list[tuple[str, str]],
    traits_by_name: dict,
    bidirectional_anti: dict,
    rng: random.Random,
) -> list[tuple[str, str]]:
    """Select between MIN_TRAITS and MAX_TRAITS new traits respecting rules."""
    target_count = rng.randint(MIN_TRAITS, MAX_TRAITS)
    chosen_names = {name for name, _ in existing_traits}
    blocked_names = set(chosen_names) | PRESERVED_TITLES
    for name in chosen_names:
        blocked_names.update(bidirectional_anti.get(name, set()))

    new_traits = []
    for _ in range(target_count):
        eligible = [
            name
            for name, info in traits_by_name.items()
            if name not in blocked_names
            and ("all" in info["char_types"] or char_type in info["char_types"])
        ]
        if not eligible:
            break

        picked_name = rng.choice(eligible)
        picked_level = rng.choice(traits_by_name[picked_name]["levels"])
        new_traits.append((picked_name, picked_level))

        blocked_names.add(picked_name)
        blocked_names.update(bidirectional_anti.get(picked_name, set()))

    return new_traits


def detect_encoding(file_path: Path) -> str:
    raw = file_path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return "utf-16"
    try:
        raw.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        return "cp1252"


def process_descr_strat(
    descr_path: Path = DESCR_STRAT,
    csv_path: Path = TRAITS_CSV,
    backup_path: Path = BACKUP_PATH,
    seed: int | None = SEED,
):
    if not csv_path.exists():
        raise FileNotFoundError(f"Could not find {csv_path.resolve()}")
    if not descr_path.exists():
        raise FileNotFoundError(f"Could not find {descr_path.resolve()}")

    rng = random.Random(seed)
    traits_by_name, bidirectional_anti, csv_char_types = load_traits(csv_path)
    if not traits_by_name:
        raise ValueError(f"No traits loaded from {csv_path.resolve()}. Check CSV columns and content.")

    encoding = detect_encoding(descr_path)

    if not backup_path.exists():
        shutil.copy2(descr_path, backup_path)

    with descr_path.open("r", encoding=encoding, newline="") as f:
        lines = f.readlines()

    default_eol = "\r\n" if any(line.endswith("\r\n") for line in lines) else "\n"

    updated_lines = []
    i = 0
    character_headers_seen = 0
    characters_updated = 0
    descr_char_types = Counter()
    unmatched_types = Counter()
    zero_new_traits_count = 0
    short_trait_rolls = 0

    while i < len(lines):
        line = lines[i]
        stripped = line.lstrip()

        is_character_header = (
            stripped.startswith("character")
            and len(stripped) > len("character")
            and stripped[len("character")].isspace()
        )

        if not is_character_header:
            updated_lines.append(line)
            i += 1
            continue

        character_headers_seen += 1
        header_body = stripped[len("character"):].strip()
        header_parts = [p.strip() for p in header_body.split(",")]
        if len(header_parts) < 2:
            updated_lines.append(line)
            i += 1
            continue

        char_type = normalize_char_type(header_parts[1])
        descr_char_types[char_type] += 1
        line_eol = "\r\n" if line.endswith("\r\n") else ("\n" if line.endswith("\n") else default_eol)

        updated_lines.append(line)
        i += 1

        existing_traits = []
        has_existing_traits_line = False
        if i < len(lines) and lines[i].lstrip().startswith("traits") and (
            len(lines[i].lstrip()) == len("traits") or lines[i].lstrip()[len("traits")].isspace()
        ):
            has_existing_traits_line = True
            existing_traits = parse_existing_traits(lines[i])
            trait_eol = (
                "\r\n" if lines[i].endswith("\r\n")
                else ("\n" if lines[i].endswith("\n") else line_eol)
            )
            i += 1
        else:
            trait_eol = line_eol

        new_traits = pick_traits_for_character(
            char_type=char_type,
            existing_traits=existing_traits,
            traits_by_name=traits_by_name,
            bidirectional_anti=bidirectional_anti,
            rng=rng,
        )

        if len(new_traits) < MIN_TRAITS:
            short_trait_rolls += 1
        if not new_traits:
            zero_new_traits_count += 1
            unmatched_types[char_type] += 1

        combined_traits = existing_traits + new_traits
        if combined_traits:
            updated_lines.append(format_traits_line(combined_traits, trait_eol))
            if new_traits:
                characters_updated += 1
        elif has_existing_traits_line:
            updated_lines.append(format_traits_line(existing_traits, trait_eol))

    with descr_path.open("w", encoding=encoding, newline="") as f:
        f.writelines(updated_lines)

    print(f"Working file: {descr_path.resolve()}")
    print(f"Backup saved to: {backup_path.resolve()}")
    print(f"Character headers matched: {character_headers_seen}")
    print(f"Characters given new traits: {characters_updated}")
    print(f"Characters receiving fewer than {MIN_TRAITS} new traits (pool exhausted/blocked): {short_trait_rolls}")
    print(f"Characters with 0 new traits added: {zero_new_traits_count}")
    print(f"Character types in descr_strat: {dict(descr_char_types)}")
    print(f"Character types in traits.csv: {dict(csv_char_types)}")
    if unmatched_types:
        print(f"Types with 0 new traits added: {dict(unmatched_types)}")


if __name__ == "__main__":
    process_descr_strat()