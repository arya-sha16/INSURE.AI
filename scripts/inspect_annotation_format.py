import json
from pathlib import Path

root = Path("datasets/raw/CarPartsDamages")

for folder in ["Car damages dataset", "Car parts dataset"]:
    path = root / folder

    print("\n" + "=" * 60)
    print("FOLDER:", folder)

    images = [
        f for f in path.rglob("*")
        if f.suffix.lower() in [".jpg", ".jpeg", ".png", ".webp"]
    ]

    annotations = list(path.rglob("*.json"))

    print("Images:", len(images))
    print("JSON files:", len(annotations))

    if annotations:
        sample = annotations[0]
        print("\nSample annotation:", sample.name)

        with open(sample, "r", encoding="utf-8") as f:
            data = json.load(f)

        print("JSON structure:")
        print(json.dumps(data, indent=2)[:2500])

