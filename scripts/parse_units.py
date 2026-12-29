
import re
import csv
import sys


def parse_units(input_file, output_file):
    units = []
    current_unit = {}

    def save_unit():
        if current_unit.get("Type"):
            units.append([
                current_unit.get("Type", ""),
                current_unit.get("Category", ""),
                current_unit.get("Ownership", "")
            ])

    with open(input_file, "r", encoding="cp1252") as file:
        for line in file:
            line = line.strip()

            # Skip comments and empty lines
            if not line or line.startswith(";"):
                continue

            # Extract unit type
            match = re.match(r"type\s+(.+)", line, re.IGNORECASE)
            if match:
                save_unit()
                current_unit = {"Type": match.group(1)}
                continue

            # Extract category
            match = re.match(r"category\s+(.+)", line, re.IGNORECASE)
            if match and current_unit:
                current_unit["Category"] = match.group(1).strip()
                continue

            # Extract ownership
            match = re.match(r"ownership\s+(.+)", line, re.IGNORECASE)
            if match and current_unit:
                current_unit["Ownership"] = match.group(1).strip()
                continue

    # Save the final unit
    save_unit()

    # Export to CSV
    with open(output_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["Type", "Category", "Ownership"])
        writer.writerows(units)

    print(f"Exported {len(units)} units to {output_file}")


if __name__ == "__main__":
    input_file = sys.argv[1] if len(sys.argv) > 1 else "export_descr_unit.txt"
    output_file = sys.argv[2] if len(sys.argv) > 2 else "units.csv"

    parse_units(input_file, output_file)
