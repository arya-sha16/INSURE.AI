import json
from pathlib import Path
from collections import Counter

root = Path("datasets/raw/CarPartsDamages")

for folder in ["Car damages dataset", "Car parts dataset"]:
    path = root / folder
    annotations = [
        f for f in path.rglob("*.json")
        if f.name.lower() != "meta.json"
        and ".cache" not in f.parts
    ]

    valid = 0
    invalid = 0
    missing_polygon = 0
    dimensions = Counter()

    for ann in annotations:
        with open(ann, "r", encoding="utf-8-sig") as f:
            data = json.load(f)

        size = data.get("size", {})
        dimensions[(size.get("width"), size.get("height"))] += 1

        for obj in data.get("objects", []):
            points = obj.get("points", {}).get("exterior", [])

            if len(points) >= 3:
                valid += 1
            else:
                invalid += 1

    print("\nDATASET:", folder)
    print("Valid polygons:", valid)
    print("Invalid polygons:", invalid)
    print("Image dimensions (most common):")
    print(dimensions.most_common(10))
