import json
from pathlib import Path
from PIL import Image

root = Path("datasets/raw/CarPartsDamages")

for folder in ["Car damages dataset", "Car parts dataset"]:
    path = root / folder

    annotations = [
        p for p in path.rglob("*.json")
        if p.name.lower() != "meta.json"
        and ".cache" not in p.parts
    ]

    checked = 0
    missing = 0
    mismatches = 0

    for ann in annotations:
        image_name = ann.name[:-5]

        # Match annotation to image in its corresponding File/img folder
        image_path = ann.parent.parent / "img" / image_name

        if not image_path.exists():
            missing += 1
            continue

        with open(ann, "r", encoding="utf-8-sig") as f:
            data = json.load(f)

        expected = data.get("size", {})
        expected_size = (expected.get("width"), expected.get("height"))

        with Image.open(image_path) as im:
            actual_size = im.size

        checked += 1

        if expected_size != actual_size:
            mismatches += 1
            if mismatches <= 5:
                print("Mismatch:", ann.name, expected_size, actual_size)

    print("\nDATASET:", folder)
    print("Annotations:", len(annotations))
    print("Verified pairs:", checked)
    print("Missing images:", missing)
    print("Dimension mismatches:", mismatches)
