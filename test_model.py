
from ultralytics import YOLO
import torch
import os

MODEL_PATH = "models/cardd_yolov8n_seg_final.pt"

print("Checking model...")

if not os.path.exists(MODEL_PATH):
    print("ERROR: Model file not found!")
else:
    model = YOLO(MODEL_PATH)

    print("Model loaded successfully!")
    print("Task:", model.task)
    print("Classes:", model.names)
    print("PyTorch version:", torch.__version__)

    if model.task == "segment":
        print("SUCCESS: Segmentation model verified!")
    else:
        print("WARNING: Model is not a segmentation model.")

