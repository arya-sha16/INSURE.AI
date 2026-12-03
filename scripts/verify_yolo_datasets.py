from pathlib import Path

root = Path("datasets/processed")

for name in ["damage_seg", "part_seg"]:
    folder = root / name

    print("\nDATASET:", name)

    for split in ["train", "val", "test"]:
        images = list((folder / "images" / split).glob("*"))
        labels = list((folder / "labels" / split).glob("*.txt"))

        print(f"{split}: Images={len(images)}, Labels={len(labels)}")

    print("YAML exists:", (folder / "data.yaml").exists())
