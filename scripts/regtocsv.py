import csv
import re
from pathlib import Path


RELIGION_BLOCK_RE = re.compile(r"^religions\s*\{(.*)\}\s*$", re.IGNORECASE)


def parse_regions(lines: list[str]) -> list[dict[str, str]]:
    records: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    extra_fields: list[str] = []

    def finalize_record() -> None:
        nonlocal current, extra_fields
        if current is None:
            return

        # Standard positional fields after the first 6 lines:
        # [region_key, settlement, faction, rebels, color_rgb, flags]
        if len(extra_fields) >= 1:
            current["stat_1"] = extra_fields[0]
        if len(extra_fields) >= 2:
            current["stat_2"] = extra_fields[1]
        if len(extra_fields) > 2:
            current["extra_fields"] = " | ".join(extra_fields[2:])

        records.append(current)
        current = None
        extra_fields = []

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        is_indented = raw_line.startswith((" ", "\t"))
        rel_match = RELIGION_BLOCK_RE.match(line)

        if not is_indented and not rel_match and current is None:
            # Start of a new region block
            current = {"region": line}
            extra_fields = []
            continue

        if current is None:
            continue

        if rel_match:
            # Parse key/value pairs inside `religions { ... }`
            tokens = rel_match.group(1).strip().split()
            for i in range(0, len(tokens) - 1, 2):
                rel_name = f"religion_{tokens[i].lower()}"
                current[rel_name] = tokens[i + 1]
            # Religions block typically closes a region entry
            finalize_record()
            continue

        # Assign known positional fields in order
        if "settlement" not in current:
            current["settlement"] = line
        elif "faction" not in current:
            current["faction"] = line
        elif "rebels" not in current:
            current["rebels"] = line
        elif "color_rgb" not in current:
            current["color_rgb"] = line
        elif "flags" not in current:
            current["flags"] = line
        else:
            extra_fields.append(line)

    finalize_record()
    return records


def convert_descr_regions_to_csv() -> Path:
    base_dir = Path(__file__).resolve().parent
    input_path = base_dir / "descr_regions.txt"
    output_path = base_dir / "descr_regions.csv"

    raw_lines = input_path.read_text(encoding="utf-8", errors="replace").splitlines()
    records = parse_regions(raw_lines)

    base_columns = [
        "region",
        "settlement",
        "faction",
        "rebels",
        "color_rgb",
        "flags",
        "stat_1",
        "stat_2",
    ]
    religion_columns = sorted(
        {key for row in records for key in row if key.startswith("religion_")}
    )
    extra_columns = [
        col for col in ["extra_fields"] if any(col in row for row in records)
    ]
    fieldnames = base_columns + religion_columns + extra_columns

    with output_path.open("w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames, restval="")
        writer.writeheader()
        writer.writerows(records)

    return output_path


if __name__ == "__main__":
    out = convert_descr_regions_to_csv()
    print(f"Wrote CSV to: {out}")