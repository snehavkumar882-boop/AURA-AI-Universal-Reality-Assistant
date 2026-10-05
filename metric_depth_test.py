import cv2
import torch
import numpy as np

from PIL import Image
from transformers import AutoImageProcessor, AutoModelForDepthEstimation


# ============================================================
# AURA — FAST METRIC DEPTH TEST
# ============================================================

MODEL_NAME = "depth-anything/Depth-Anything-V2-Metric-Outdoor-Small-hf"

print()
print("=" * 60)
print(" AURA — FAST METRIC DEPTH")
print("=" * 60)

# ------------------------------------------------------------
# DEVICE
# ------------------------------------------------------------

if torch.backends.mps.is_available():
    device = torch.device("mps")
    print("Using Apple Silicon GPU (MPS)")
else:
    device = torch.device("cpu")
    print("Using CPU")

# ------------------------------------------------------------
# LOAD MODEL
# ------------------------------------------------------------

print("Loading metric depth model...")

processor = AutoImageProcessor.from_pretrained(
    MODEL_NAME
)

model = AutoModelForDepthEstimation.from_pretrained(
    MODEL_NAME
)

model = model.to(device)
model.eval()

print("Metric depth model ready.")
print()

# ------------------------------------------------------------
# CAMERA
# ------------------------------------------------------------

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    raise RuntimeError("Could not open webcam.")

# Only run depth periodically.
DEPTH_INTERVAL = 20

frame_count = 0

last_depth = None
last_center_distance = None


# ------------------------------------------------------------
# MAIN LOOP
# ------------------------------------------------------------

while True:

    success, frame = camera.read()

    if not success:
        break

    frame_count += 1

    # --------------------------------------------------------
    # DEPTH INFERENCE
    # --------------------------------------------------------

    if frame_count % DEPTH_INTERVAL == 0:

        # Resize only for depth processing.
        small_frame = cv2.resize(
            frame,
            (518, 518)
        )

        rgb = cv2.cvtColor(
            small_frame,
            cv2.COLOR_BGR2RGB
        )

        image = Image.fromarray(rgb)

        inputs = processor(
            images=image,
            return_tensors="pt"
        )

        inputs = {
            key: value.to(device)
            for key, value in inputs.items()
        }

        with torch.no_grad():

            outputs = model(**inputs)

        # ----------------------------------------------------
        # NUMERIC METRIC DEPTH
        # ----------------------------------------------------

        predicted_depth = outputs.predicted_depth

        predicted_depth = torch.nn.functional.interpolate(
            predicted_depth.unsqueeze(1),
            size=(518, 518),
            mode="bicubic",
            align_corners=False
        )

        depth = (
            predicted_depth[0, 0]
            .detach()
            .cpu()
            .numpy()
        )

        # ----------------------------------------------------
        # CENTER DEPTH
        # ----------------------------------------------------

        center_y = depth.shape[0] // 2
        center_x = depth.shape[1] // 2

        # Use a small region instead of one pixel.
        region = depth[
            center_y - 20:center_y + 20,
            center_x - 20:center_x + 20
        ]

        last_center_distance = float(
            np.median(region)
        )

        last_depth = depth

    # --------------------------------------------------------
    # DISPLAY
    # --------------------------------------------------------

    display = frame.copy()

    cv2.putText(
        display,
        "AURA | METRIC DEPTH",
        (20, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (255, 255, 255),
        2
    )

    if last_center_distance is not None:

        cv2.putText(
            display,
            f"Center distance: {last_center_distance:.2f} m",
            (20, 75),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2
        )

    cv2.putText(
        display,
        "Depth updates every 20 frames",
        (20, 110),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (255, 255, 255),
        1
    )

    cv2.putText(
        display,
        "Press Q to quit",
        (20, display.shape[0] - 20),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (255, 255, 255),
        1
    )

    cv2.imshow(
        "AURA - Metric Depth",
        display
    )

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break


camera.release()
cv2.destroyAllWindows()

print()
print("Metric depth test finished.")