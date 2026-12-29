import csv

INPUT_CSV = "regions.csv"
OUT_REGIONS_NAMES = "imperial_regions_names.txt"
OUT_NAMES_LOOKUP = "imperial_names_lookup.txt"

def generate_m2tw_name_files():
    region_name_lines = []
    lookup_lines = []

    with open(INPUT_CSV, mode="r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)

        for row in reader:
            province_id = row.get("NAME", "").strip()         # e.g., Galway_Province
            settlement_id = row.get("SHORT NAME", "").strip() # e.g., Galway

            if not province_id or not settlement_id:
                continue

            # Replace underscores with spaces for the in-game display name
            province_display = province_id.replace("_", " ")
            settlement_display = settlement_id.replace("_", " ")

            # Format 1: imperial_regions_names.txt
            # {Galway}Galway
            # {Galway_Province}Galway Province
            region_name_lines.append(f"{{{settlement_id}}}{settlement_display}")
            region_name_lines.append(f"{{{province_id}}}{province_display}")

            # Format 2: imperial_names_lookup.txt
            # Galway
            # Galway_Province
            lookup_lines.append(settlement_id)
            lookup_lines.append(province_id)

    # Write imperial_regions_names.txt in UTF-16 (standard for M2TW text/*.txt files)
    with open(OUT_REGIONS_NAMES, mode="w", encoding="utf-16", newline="\r\n") as f:
        f.write("\n".join(region_name_lines) + "\n")

    # Write imperial_names_lookup.txt in UTF-8
    with open(OUT_NAMES_LOOKUP, mode="w", encoding="utf-8", newline="\r\n") as f:
        f.write("\n".join(lookup_lines) + "\n")

    print(f"Done! Processed {len(lookup_lines) // 2} regions.")
    print(f"Created: {OUT_REGIONS_NAMES} (UTF-16) and {OUT_NAMES_LOOKUP} (UTF-8)")

if __name__ == "__main__":
    generate_m2tw_name_files()