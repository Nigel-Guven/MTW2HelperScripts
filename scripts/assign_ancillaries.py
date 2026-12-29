import csv
import random
import shutil
from collections import Counter
from pathlib import Path

ANCILLARIES_CSV = Path("ancillaries.csv")
DESCR_STRAT = Path("descr_strat.txt")
BACKUP_PATH = Path("descr_strat_ancillaries.bak")

# Set to an integer (e.g. 42) for reproducible runs, or None for fresh randomness each run
SEED = None

# Ancillary types that can only be assigned once across the entire campaign
UNIQUE_ANCILLARY_TYPES = {"relic", "codex"}

# Culture -> factions mapping (normalized to lowercase)
CULTURE_TO_FACTIONS = {
    "mesoamerican": {
        "aztecs", "apachean", "mayans", "chichimeca", "tarascans", "tlaxcalans",
    },
    "northern_european": {
        "england", "france", "hre", "scotland", "denmark", "norway",
        "ireland", "wales", "jerusalem", "antioch", "teutonic_order", "edessa",
    },
    "middle_eastern": {
        "moors", "turks", "egypt", "mongols", "tuareg", "damascus",
        "azumi", "ismailites", "uyunids",
    },
    "eastern_european": {
        "russia", "poland", "hungary", "timurids", "lithuania", "novgorod",
    },
    "greek": {
        "byzantium", "cilicia", "trebizond", "georgia",
    },
    "southern_european": {
        "venice", "spain", "sicily", "milan", "portugal", "papal_states",
        "naples", "genoa", "savoy",
    },
    "asian": {
        "manchuria", "ming", "korea", "vietnam", "burma", "japan",
    },
    "dzungar": {
        "dzungaria",
    },
    "indian": {
        "india",
    },
    "malian": {
        "mali",
    },
    "zimbabwe": {
        "zimbabwe",
    },
}


def _normalize_col_key(key: str) -> str:
    return "".join(ch for ch in (key or "").strip().lower() if ch.isalnum())


def _normalize_token(val: str) -> str:
    return " ".join((val or "").strip().lower().replace("-", "_").split()).replace(" ", "_")


def expand_excluded_factions(raw_entries: set[str]) -> set[str]:
    """Expand culture names to their constituent factions and keep direct faction names."""
    expanded = set()
    for entry in raw_entries:
        token = _normalize_token(entry)
        if not token:
            continue
        if token in CULTURE_TO_FACTIONS:
            expanded.update(CULTURE_TO_FACTIONS[token])
        else:
            expanded.add(token)
    return expanded


def load_ancillaries(csv_path: Path):
    """
    Load ancillaries from CSV with columns:
      Ancillary Name, Type, Excluded Ancillaries, Excluded Cultures
    (Also supports 3-column CSVs without Type for backwards compatibility.)
    """
    ancillaries = {}
    bidirectional_excluded = {}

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
        return ancillaries, bidirectional_excluded

    first_row = [c.strip() for c in rows[0]]
    col_map = {_normalize_col_key(c): idx for idx, c in enumerate(first_row)}

    has_header = (
        "ancillaryname" in col_map
        or "ancillary" in col_map
        or "type" in col_map
        or "excludedancillaries" in col_map
        or "excludedcultures" in col_map
    )

    if has_header:
        name_idx = col_map.get("ancillaryname", col_map.get("ancillary", 0))
        if "type" in col_map:
            type_idx = col_map["type"]
            excl_anc_idx = col_map.get("excludedancillaries", col_map.get("excludedancillary", 2))
            excl_cult_idx = col_map.get("excludedcultures", col_map.get("excludedculture", 3))
        else:
            type_idx = None
            excl_anc_idx = col_map.get("excludedancillaries", col_map.get("excludedancillary", 1))
            excl_cult_idx = col_map.get("excludedcultures", col_map.get("excludedculture", 2))
        data_rows = rows[1:]
    else:
        if len(first_row) >= 4:
            name_idx, type_idx, excl_anc_idx, excl_cult_idx = 0, 1, 2, 3
        else:
            name_idx, type_idx, excl_anc_idx, excl_cult_idx = 0, None, 1, 2
        data_rows = rows

    for row in data_rows:
        name = row[name_idx].strip() if name_idx < len(row) else ""
        anc_type = _normalize_token(row[type_idx]) if (type_idx is not None and type_idx < len(row)) else ""
        excl_anc_col = row[excl_anc_idx].strip() if excl_anc_idx < len(row) else ""
        excl_cult_col = row[excl_cult_idx].strip() if excl_cult_idx < len(row) else ""

        if not name:
            continue

        excl_ancs = {
            a.strip()
            for a in excl_anc_col.split(",")
            if a.strip()
        }
        raw_excl_entries = {
            c.strip()
            for c in excl_cult_col.split(",")
            if c.strip()
        }
        excl_factions = expand_excluded_factions(raw_excl_entries)

        if name not in ancillaries:
            ancillaries[name] = {
                "type": anc_type,
                "excluded_ancillaries": set(),
                "excluded_factions": set(),
            }
        elif anc_type and not ancillaries[name]["type"]:
            ancillaries[name]["type"] = anc_type

        ancillaries[name]["excluded_ancillaries"].update(excl_ancs)
        ancillaries[name]["excluded_factions"].update(excl_factions)

        bidirectional_excluded.setdefault(name, set()).update(excl_ancs)
        for other in excl_ancs:
            bidirectional_excluded.setdefault(other, set()).add(name)

    return ancillaries, bidirectional_excluded


def parse_existing_ancillaries(anc_line: str) -> list[str]:
    """Parse 'ancillaries crown_ireland, title_limerick' into ['crown_ireland', 'title_limerick']."""
    cleaned = anc_line.replace("\r", "").replace("\n", "").strip()
    body = cleaned[len("ancillaries"):].strip()
    if not body:
        return []
    return [entry.strip() for entry in body.split(",") if entry.strip()]


def format_ancillaries_line(anc_list: list[str], line_ending: str) -> str:
    return f"ancillaries {', '.join(anc_list)}{line_ending}"


def is_keyword_line(line: str, keyword: str) -> bool:
    stripped = line.lstrip()
    return (
        stripped.startswith(keyword)
        and (len(stripped) == len(keyword) or stripped[len(keyword)].isspace())
    )


def collect_preexisting_unique_ancillaries(lines: list[str], ancillaries: dict) -> set[str]:
    """Find any Relic or Codex ancillaries already present in descr_strat before assigning new ones."""
    used_unique = set()
    for line in lines:
        if is_keyword_line(line, "ancillaries"):
            for anc in parse_existing_ancillaries(line):
                anc_type = ancillaries.get(anc, {}).get("type", "")
                if anc_type in UNIQUE_ANCILLARY_TYPES:
                    used_unique.add(anc)
    return used_unique


def pick_one_ancillary(
    faction_name: str,
    existing_ancs: list[str],
    ancillaries: dict,
    bidirectional_excluded: dict,
    used_unique_ancillaries: set[str],
    rng: random.Random,
) -> str | None:
    """Pick 1 valid ancillary respecting faction exclusions, anti-ancillaries, and Relic/Codex uniqueness."""
    faction_key = _normalize_token(faction_name)
    blocked = set(existing_ancs) | used_unique_ancillaries
    for anc in existing_ancs:
        blocked.update(bidirectional_excluded.get(anc, set()))

    eligible = [
        name
        for name, info in ancillaries.items()
        if name not in blocked
        and faction_key not in info["excluded_factions"]
    ]
    if not eligible:
        return None

    picked = rng.choice(eligible)
    if ancillaries[picked]["type"] in UNIQUE_ANCILLARY_TYPES:
        used_unique_ancillaries.add(picked)
    return picked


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
    csv_path: Path = ANCILLARIES_CSV,
    backup_path: Path = BACKUP_PATH,
    seed: int | None = SEED,
):
    if not csv_path.exists():
        raise FileNotFoundError(f"Could not find {csv_path.resolve()}")
    if not descr_path.exists():
        raise FileNotFoundError(f"Could not find {descr_path.resolve()}")

    rng = random.Random(seed)
    ancillaries, bidirectional_excluded = load_ancillaries(csv_path)
    if not ancillaries:
        raise ValueError(f"No ancillaries loaded from {csv_path.resolve()}. Check CSV columns and content.")

    encoding = detect_encoding(descr_path)

    if not backup_path.exists():
        shutil.copy2(descr_path, backup_path)

    with descr_path.open("r", encoding=encoding, newline="") as f:
        lines = f.readlines()

    default_eol = "\r\n" if any(line.endswith("\r\n") for line in lines) else "\n"
    used_unique_ancillaries = collect_preexisting_unique_ancillaries(lines, ancillaries)

    updated_lines = []
    i = 0
    current_faction = ""
    named_chars_seen = 0
    named_chars_with_army = 0
    characters_updated = 0
    skipped_no_army = 0
    skipped_other_types = Counter()

    while i < len(lines):
        line = lines[i]

        # Track current faction header: e.g. "faction ireland, balanced smith"
        if is_keyword_line(line, "faction"):
            faction_body = line.lstrip()[len("faction"):].strip()
            current_faction = _normalize_token(faction_body.split(",")[0])
            updated_lines.append(line)
            i += 1
            continue

        # Match 'character...' header (but NOT 'character_record...')
        if not is_keyword_line(line, "character"):
            updated_lines.append(line)
            i += 1
            continue

        header_body = line.lstrip()[len("character"):].strip()
        header_parts = [p.strip() for p in header_body.split(",")]
        if len(header_parts) < 2:
            updated_lines.append(line)
            i += 1
            continue

        char_type = " ".join(header_parts[1].lower().replace("_", " ").split())
        if char_type != "named character":
            skipped_other_types[char_type] += 1
            updated_lines.append(line)
            i += 1
            continue

        named_chars_seen += 1
        line_eol = "\r\n" if line.endswith("\r\n") else ("\n" if line.endswith("\n") else default_eol)

        # Keep character header line
        updated_lines.append(line)
        i += 1

        # Keep optional traits line if present right after character header
        if i < len(lines) and is_keyword_line(lines[i], "traits"):
            updated_lines.append(lines[i])
            i += 1

        # Check optional existing ancillaries line right after traits (or header)
        existing_ancs = []
        has_existing_anc_line = False
        anc_eol = line_eol
        if i < len(lines) and is_keyword_line(lines[i], "ancillaries"):
            has_existing_anc_line = True
            existing_ancs = parse_existing_ancillaries(lines[i])
            anc_eol = (
                "\r\n" if lines[i].endswith("\r\n")
                else ("\n" if lines[i].endswith("\n") else line_eol)
            )
            i += 1

        # Only land-based named characters with an 'army' block receive an ancillary
        has_army = i < len(lines) and is_keyword_line(lines[i], "army")
        if not has_army:
            skipped_no_army += 1
            if has_existing_anc_line:
                updated_lines.append(format_ancillaries_line(existing_ancs, anc_eol))
            continue

        named_chars_with_army += 1
        picked = pick_one_ancillary(
            faction_name=current_faction,
            existing_ancs=existing_ancs,
            ancillaries=ancillaries,
            bidirectional_excluded=bidirectional_excluded,
            used_unique_ancillaries=used_unique_ancillaries,
            rng=rng,
        )

        combined_ancs = existing_ancs + ([picked] if picked else [])
        if combined_ancs:
            updated_lines.append(format_ancillaries_line(combined_ancs, anc_eol))
            if picked:
                characters_updated += 1
        elif has_existing_anc_line:
            updated_lines.append(format_ancillaries_line(existing_ancs, anc_eol))

    with descr_path.open("w", encoding=encoding, newline="") as f:
        f.writelines(updated_lines)

    print(f"Working file: {descr_path.resolve()}")
    print(f"Backup saved to: {backup_path.resolve()}")
    print(f"Loaded ancillaries from CSV: {len(ancillaries)}")
    print(f"Named characters found: {named_chars_seen}")
    print(f"Named characters with army (eligible): {named_chars_with_army}")
    print(f"Characters given 1 new ancillary: {characters_updated}")
    print(f"Unique Relic/Codex ancillaries claimed: {sorted(used_unique_ancillaries)}")
    print(f"Named characters skipped (no army): {skipped_no_army}")
    if skipped_other_types:
        print(f"Non-general character types skipped: {dict(skipped_other_types)}")


if __name__ == "__main__":
    process_descr_strat()