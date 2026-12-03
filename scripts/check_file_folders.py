from pathlib import Path

root = Path("datasets/raw/CarPartsDamages")

for folder in ["Car parts dataset", "Car damages dataset"]:
    path = root / folder

    print("\nDATASET:", folder)

    for file_dir in sorted(path.glob("File*")):
        images = list((file_dir / "img").glob("*"))
        annotations = list((file_dir / "ann").glob("*.json"))

        print(
            file_dir.name,
            "| Images:", len(images),
            "| Annotations:", len(annotations)
        )
