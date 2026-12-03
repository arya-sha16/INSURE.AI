from pathlib import Path
from collections import Counter

root = Path("datasets/raw/CarPartsDamages")

for folder in ["Car parts dataset", "Car damages dataset"]:
    path = root / folder

    print("\nDATASET:", folder)

    for subfolder in ["img", "ann"]:
        files = [
            p for p in path.rglob("*")
            if p.is_file()
            and p.suffix.lower() in (
                [".jpg", ".jpeg", ".png", ".webp"]
                if subfolder == "img" else [".json"]
            )
            and ".cache" not in p.parts
            and subfolder in p.parts
        ]

        print(f"\n{subfolder.upper()} files:", len(files))

        counts = Counter(
            str(p.parent.relative_to(path))
            for p in files
        )

        for directory, count in counts.most_common(15):
            print(directory, ":", count)
