import json
from pathlib import Path
from collections import Counter

root = Path("datasets/raw/CarPartsDamages")
image_exts = {".jpg", ".jpeg", ".png", ".webp"}

for folder in ["Car damages dataset", "Car parts dataset"]:
    path = root / folder

    images = [
        f for f in path.rglob("*")
        if f.is_file() and f.suffix.lower() in image_exts
    ]

    image_names = {f.name.lower() for f in images}

    annotations = [
        f for f in path.rglob("*.json")
        if f.name.lower() != "meta.json"
        and ".cache" not in f.parts
    ]

    classes = Counter()
    total_objects = 0
    matched = 0
    missing = []

    for ann in annotations:
        with open(ann, "r", encoding="utf-8-sig") as f:
            data = json.load(f)

        image_name = ann.name[:-5].lower()

        if image_name in image_names:
            matched += 1
        else:
            missing.append(image_name)

        for obj in data.get("objects", []):
            classes[obj.get("classTitle", "Unknown")] += 1
            total_objects += 1

    print("\n" + "=" * 55)
    print("FOLDER:", folder)
    print("Images:", len(images))
    print("Annotations:", len(annotations))
    print("Matched annotations:", matched)
    print("Unmatched annotations:", len(missing))
    print("Total annotated objects:", total_objects)

    print("\nCLASS COUNTS:")
    for name, count in classes.most_common():
        print(f"{name}: {count}")

    if missing:
        print("\nSample unmatched image names:")
        print(missing[:10])

