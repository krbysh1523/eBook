import os
import re

FOLDER = "."  # change path if needed, e.g. r"C:\Books"

for filename in os.listdir(FOLDER):
    if not filename.lower().endswith(".epub"):
        continue

    original = filename

    # Remove known junk prefix
    name = filename.replace("_OceanofPDF.com_", "")

    # Remove file extension for cleaning
    base, ext = os.path.splitext(name)

    # Replace underscores with spaces
    base = base.replace("_", " ")

    # Normalize dash spacing
    base = re.sub(r"\s*-\s*", " - ", base)

    # Remove duplicate spaces
    base = re.sub(r"\s+", " ", base).strip()

    new_name = base + ext

    # Rename if different
    if new_name != original:
        os.rename(
            os.path.join(FOLDER, original),
            os.path.join(FOLDER, new_name)
        )
        print(f"Renamed:\n  {original}\n  → {new_name}\n")
