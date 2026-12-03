import json
import random
import shutil
from pathlib import Path
from PIL import Image

SOURCE = Path("datasets/raw/CarPartsDamages")
OUTPUT = Path("datasets/processed")

DATASETS = {
    "damage_seg": {
        "folder": "Car parts dataset",
        "classes": [
            "Broken part", "Corrosion", "Cracked", "Dent",
            "Flaking", "Missing part", "Paint chip", "Scratch"
        ]
    },
    "part_seg": {
        "folder": "Car damages dataset",
        "classes": [
            "Back-door", "Back-wheel", "Back-window",
            "Back-windshield", "Back-bumper", "Fender",
            "Front-bumper", "Front-door", "Front-wheel",
            "Front-window", "Grille", "Headlight", "Hood",
            "License-plate", "Mirror", "Quarter-panel",
            "Rocker-panel", "Roof", "Tail-light", "Trunk",
            "Windshield"
        ]
    }
}

def prepare_dataset(name, config):
    source = SOURCE / config["folder"]
    output = OUTPUT / name
    classes = config["classes"]
    class_map = {c.casefold(): i for i, c in enumerate(classes)}

    if output.exists() and any(output.iterdir()):
        raise RuntimeError(
            f"{output} already contains files. "
            "Stopping to protect existing data."
        )

    annotations = [
        p for p in source.rglob("*.json")
        if p.name.lower() != "meta.json"
        and ".cache" not in p.parts
    ]

    records = []

    print(f"\nPreparing {name}...")

    for ann in annotations:
        image_name = ann.name[:-5]
        img = ann.parent.parent / "img" / image_name

        if not img.exists():
            raise FileNotFoundError(f"Image missing: {img}")

        with open(ann, "r", encoding="utf-8-sig") as f:
            data = json.load(f)

        with Image.open(img) as im:
            width, height = im.size

        size = data.get("size", {})
        if (size.get("width"), size.get("height")) != (width, height):
            raise ValueError(f"Dimension mismatch: {img}")

        label_lines = []

        for obj in data.get("objects", []):
            title = obj.get("classTitle", "")
            if title.casefold() not in class_map:
                raise ValueError(f"Unknown class '{title}' in {ann}")

            points = obj.get("points", {}).get("exterior", [])

            if len(points) < 3:
                continue

            normalized = []

            for x, y in points:
                if not (0 <= x <= width and 0 <= y <= height):
                    raise ValueError(f"Out-of-bounds polygon in {ann}")

                normalized.extend([
                    f"{x / width:.6f}",
                    f"{y / height:.6f}"
                ])

            class_id = class_map[title.casefold()]
            label_lines.append(
                str(class_id) + " " + " ".join(normalized)
            )

        if not label_lines:
            raise ValueError(f"No valid polygons in {ann}")

        unique_name = "__".join(
            img.relative_to(source).with_suffix("").parts
        ) + img.suffix.lower()

        records.append((img, unique_name, label_lines))

    random.Random(42).shuffle(records)

    total = len(records)
    train_end = int(total * 0.8)
    val_end = train_end + int(total * 0.1)

    splits = {
        "train": records[:train_end],
        "val": records[train_end:val_end],
        "test": records[val_end:]
    }

    for split, items in splits.items():
        image_dir = output / "images" / split
        label_dir = output / "labels" / split

        image_dir.mkdir(parents=True, exist_ok=True)
        label_dir.mkdir(parents=True, exist_ok=True)

        for img, filename, lines in items:
            shutil.copy2(img, image_dir / filename)

            label_path = label_dir / (Path(filename).stem + ".txt")
            label_path.write_text(
                "\n".join(lines), encoding="utf-8"
            )

    yaml_path = output / "data.yaml"
    yaml_text = (
        f"path: {output.resolve().as_posix()}\n"
        "train: images/train\n"
        "val: images/val\n"
        "test: images/test\n"
        "names:\n"
    )

    for i, class_name in enumerate(classes):
        yaml_text += f'  {i}: "{class_name}"\n'

    yaml_path.write_text(yaml_text, encoding="utf-8")

    print("Total images:", total)
    for split, items in splits.items():
        print(f"{split}: {len(items)} images")
    print("Classes:", len(classes))
    print("Saved:", output)


if __name__ == "__main__":
    for name, config in DATASETS.items():
        prepare_dataset(name, config)

    print("\nSUCCESS: Both YOLO segmentation datasets created!")
