from pathlib import Path

ROOT = Path("datasets/raw")

for dataset in ROOT.iterdir():
    if not dataset.is_dir():
        continue

    print("\n" + "=" * 50)
    print("DATASET:", dataset.name)

    files = list(dataset.rglob("*"))

    images = [
        f for f in files
        if f.suffix.lower() in [".jpg", ".jpeg", ".png", ".webp"]
    ]

    annotations = [
        f for f in files
        if f.suffix.lower() in [".json", ".xml", ".txt", ".yaml", ".csv"]
    ]

    print("Images:", len(images))
    print("Annotation files:", len(annotations))

    print("\nSample annotation files:")
    for f in annotations[:20]:
        print(f.relative_to(dataset))
