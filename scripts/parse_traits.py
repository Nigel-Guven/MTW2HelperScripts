
import re
import csv
import sys


def parse_traits(input_file, output_file):
    results = []

    current_trait = None
    current_characters = ""
    current_antitraits = ""
    level_number = 0

    with open(input_file, "r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()

            # Identify a new trait
            trait_match = re.match(r"Trait\s+(\w+)", line)

            if trait_match:
                current_trait = trait_match.group(1)
                current_characters = ""
                current_antitraits = ""
                level_number = 0
                continue

            # Identify character types
            characters_match = re.match(r"Characters\s+(.+)", line)

            if characters_match and current_trait:
                current_characters = characters_match.group(1).strip()
                continue

            # Identify antitraits
            antitraits_match = re.match(r"AntiTraits\s+(.+)", line)

            if antitraits_match and current_trait:
                current_antitraits = antitraits_match.group(1).strip()
                continue

            # Identify a level within the current trait
            level_match = re.match(r"Level\s+(\w+)", line)

            if level_match and current_trait:
                level_number += 1

                results.append([
                    current_trait,
                    level_number,
                    current_characters,
                    current_antitraits
                ])

    # Export to CSV
    with open(output_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        writer.writerow([
            "Trait Name",
            "Level",
            "Character Types",
            "AntiTraits"
        ])

        writer.writerows(results)

    print(f"Exported {len(results)} trait levels to {output_file}")


if __name__ == "__main__":
    input_file = sys.argv[1] if len(sys.argv) > 1 else "export_descr_character_traits.txt"
    output_file = sys.argv[2] if len(sys.argv) > 2 else "traits.csv"

    parse_traits(input_file, output_file)
