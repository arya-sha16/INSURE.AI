from pathlib import Path

root = Path("datasets/raw/CarPartsDamages/Car parts dataset")

print("\nFIRST 15 IMAGES:")
images = [
    p for p in root.rglob("*")
    if p.suffix.lower() in [".jpg", ".jpeg", ".png", ".webp"]
    and ".cache" not in p.parts
]

for p in images[:15]:
    print(p.relative_to(root))

print("\nFIRST 15 ANNOTATIONS:")
annotations = [
    p for p in root.rglob("*.json")
    if p.name.lower() != "meta.json"
    and ".cache" not in p.parts
]

for p in annotations[:15]:
    print(p.relative_to(root))
