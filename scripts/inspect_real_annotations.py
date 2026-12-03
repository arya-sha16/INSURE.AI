import json
from pathlib import Path

root = Path("datasets/raw/CarPartsDamages")

for folder in ["Car damages dataset", "Car parts dataset"]:
    path = root / folder

    annotations = [
        f for f in path.rglob("*.json")
        if f.name.lower() != "meta.json"
        and ".cache" not in f.parts
    ]

    print("\n" + "=" * 60)
    print("DATASET:", folder)

    if not annotations:
        print("No individual annotations found!")
        continue

    sample = annotations[0]

    print("Sample file:", sample.relative_to(path))

    with open(sample, "r", encoding="utf-8") as f:
        data = json.load(f)

    print("\nTop-level keys:", list(data.keys()))

    print("\nActual annotation structure:")
    print(json.dumps(data, indent=2)[:4000])

