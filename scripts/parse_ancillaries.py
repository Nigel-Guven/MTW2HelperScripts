import re
import csv
import sys


def parse_ancillaries(input_file, output_file):
    ancillaries = []

    current_ancillary = None
    excluded_ancillaries = ""
    ancillary_type = ""
    excluded_cultures = ""

    def save_ancillary():
        if current_ancillary:
            ancillaries.append([
                current_ancillary,
                ancillary_type,
                excluded_ancillaries,
                excluded_cultures
            ])

    with open(input_file, "r", encoding="utf-8-sig") as file:
        for line in file:
            line = line.strip()

            # Identify a new ancillary
            ancillary_match = re.match(r"Ancillary\s+(\S+)", line)
            if ancillary_match:
                save_ancillary()
                current_ancillary = ancillary_match.group(1)
                ancillary_type = ""
                excluded_ancillaries = ""
                excluded_cultures = ""
                continue

            # Identify ancillary type
            ancillary_type_match = re.match(r"Type\s+(.+)", line)
            if ancillary_type_match:
                ancillary_type = ancillary_type_match.group(1).strip()
                continue

            # Identify excluded ancillaries
            excluded_ancillaries_match = re.match(r"ExcludedAncillaries\s+(.+)", line)
            if excluded_ancillaries_match:
                excluded_ancillaries = excluded_ancillaries_match.group(1).strip()
                continue

            # Identify excluded cultures
            excluded_cultures_match = re.match(r"ExcludeCultures\s+(.+)", line)
            if excluded_cultures_match:
                excluded_cultures = excluded_cultures_match.group(1).strip()
                continue

    save_ancillary()

    with open(output_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            "Ancillary Name",
            "Type",
            "Excluded Ancillaries",
            "Excluded Cultures"
        ])
        writer.writerows(ancillaries)

    print(f"Exported {len(ancillaries)} ancillaries to {output_file}")


if __name__ == "__main__":
    input_file = sys.argv[1] if len(sys.argv) > 1 else "export_descr_ancillaries.txt"
    output_file = sys.argv[2] if len(sys.argv) > 2 else "ancillaries.csv"
    parse_ancillaries(input_file, output_file)