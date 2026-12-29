
import csv

INPUT_FILE = "regions.csv"
OUTPUT_FILE = "descr_regions.txt"

def convert_regions():
    with open(INPUT_FILE, "r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)

        with open(OUTPUT_FILE, "w", encoding="utf-8", newline="\n") as output_file:

            for row in reader:
                output_file.write(f"{row['NAME']}\n")
                output_file.write(f"\t{row['SHORT NAME']}\n")
                output_file.write(f"\t{row['FACTION CREATOR']}\n")
                output_file.write(f"\t{row['REBEL TYPE']}\n")
                output_file.write(f"\t{row['RGB']}\n")
                output_file.write(f"\t{row['MECHANICS']}\n")
                output_file.write(f"\t{row['TRIUMPH_LEVEL']}\n")
                output_file.write(f"\t{row['AGRI_LEVEL']}\n")
                output_file.write(f"\t{row['RELIGIONS']}\n")

    print(f"Conversion complete! Output saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    convert_regions()
