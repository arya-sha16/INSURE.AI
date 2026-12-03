from pathlib import Path
from collections import Counter

root = Path("datasets/raw/CarPartsDamages")

for folder in ["Car parts dataset", "Car damages dataset"]:
    path = root / folder

    print("\nDATASET:", folder)

    counts = Counter()

    for img in path.rglob("*"):
        if img.suffix.lower() in [".jpg", ".jpeg", ".png", ".webp"]:
            if ".cache" not in img.parts:
                relative = img.relative_to(path)
                counts[relative.parts[0]] += 1

    for directory, count in sorted(counts.items()):
        print(directory, ":", count)
