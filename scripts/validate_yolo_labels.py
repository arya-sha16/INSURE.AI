from pathlib import Path
import math

root = Path("datasets/processed")

configs = {
    "damage_seg": 8,
    "part_seg": 21
}

for name, num_classes in configs.items():
    dataset = root / name
    print("\n==========", name, "==========")

    total_labels = 0
    total_polygons = 0
    errors = []

    for split in ["train", "val", "test"]:
        image_dir = dataset / "images" / split
        label_dir = dataset / "labels" / split

        images = {
            p.stem for p in image_dir.iterdir()
            if p.is_file()
        }

        labels = {
            p.stem for p in label_dir.glob("*.txt")
        }

        missing_labels = images - labels
        missing_images = labels - images

        if missing_labels:
            errors.append(f"{split}: {len(missing_labels)} images without labels")

        if missing_images:
            errors.append(f"{split}: {len(missing_images)} labels without images")

        for label in label_dir.glob("*.txt"):
            total_labels += 1

            for line_no, line in enumerate(
                label.read_text(encoding="utf-8").splitlines(), 1
            ):
                values = line.split()

                try:
                    if len(values) < 7 or (len(values) - 1) % 2 != 0:
                        raise ValueError("Invalid polygon format")

                    class_id = int(values[0])
                    coords = [float(v) for v in values[1:]]

                    if not 0 <= class_id < num_classes:
                        raise ValueError("Invalid class ID")

                    if not all(math.isfinite(v) and 0 <= v <= 1 for v in coords):
                        raise ValueError("Coordinates outside 0-1")

                    total_polygons += 1

                except Exception as e:
                    errors.append(f"{label.name}, line {line_no}: {e}")

        print(
            split,
            "| Images:", len(images),
            "| Labels:", len(labels)
        )

    print("Total label files:", total_labels)
    print("Valid polygons:", total_polygons)
    print("YAML exists:", (dataset / "data.yaml").exists())

    if errors:
        print("ERRORS:", len(errors))
        for error in errors[:15]:
            print(" -", error)
    else:
        print("RESULT: ALL CHECKS PASSED")
