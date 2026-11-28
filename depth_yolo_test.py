from ultralytics import YOLO
from transformers import pipeline
from PIL import Image
import numpy as np
import matplotlib.pyplot as plt

# -----------------------------
# Load models
# -----------------------------

yolo_model = YOLO("yolo11n.pt")

depth_model = pipeline(
    "depth-estimation",
    model="depth-anything/Depth-Anything-V2-Small-hf"
)

# -----------------------------
# Load image
# -----------------------------

image = Image.open("bus.jpg")

# -----------------------------
# Run YOLO
# -----------------------------

yolo_results = yolo_model(image, verbose=False)

# -----------------------------
# Run depth estimation
# -----------------------------

depth_result = depth_model(image)

depth_map = np.array(depth_result["depth"])

# -----------------------------
# Convert image for drawing
# -----------------------------

image_array = np.array(image)

# -----------------------------
# Display image + detections
# -----------------------------

plt.figure(figsize=(12, 7))

plt.imshow(image_array)

for result in yolo_results:

    for box in result.boxes:

        confidence = float(box.conf[0])

        if confidence < 0.70:
            continue

        class_id = int(box.cls[0])
        class_name = result.names[class_id]

        x1, y1, x2, y2 = box.xyxy[0].tolist()

        x1 = int(x1)
        y1 = int(y1)
        x2 = int(x2)
        y2 = int(y2)

        # Keep coordinates inside depth map
        x1 = max(0, min(x1, depth_map.shape[1] - 1))
        x2 = max(0, min(x2, depth_map.shape[1]))

        y1 = max(0, min(y1, depth_map.shape[0] - 1))
        y2 = max(0, min(y2, depth_map.shape[0]))

        # Extract depth inside object
        object_depth = depth_map[y1:y2, x1:x2]

        median_depth = np.median(object_depth)

        # Draw bounding box
        rectangle = plt.Rectangle(
            (x1, y1),
            x2 - x1,
            y2 - y1,
            fill=False,
            linewidth=2
        )

        plt.gca().add_patch(rectangle)

        # Label
        label = f"{class_name} | Depth: {median_depth:.0f}"

        plt.text(
            x1,
            y1 - 5,
            label,
            fontsize=10,
            backgroundcolor="white"
        )

        print(
            f"Object: {class_name} | "
            f"Confidence: {confidence:.2f} | "
            f"Median Depth: {median_depth:.2f}"
        )

plt.title("AURA - Object Detection + Relative Depth")
plt.axis("off")
plt.tight_layout()
plt.show()