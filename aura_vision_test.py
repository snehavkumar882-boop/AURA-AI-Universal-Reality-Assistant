import cv2
import torch
import numpy as np
import supervision as sv

from PIL import Image
from transformers import AutoImageProcessor, AutoModelForDepthEstimation

from rfdetr import RFDETRSmall
from rfdetr.assets.coco_classes import COCO_CLASSES
from trackers import ByteTrackTracker


# ============================================================
# AURA VISION ENGINE — DETECTION + TRACKING + METRIC DEPTH
# ============================================================

RFDETR_CONFIDENCE = 0.55
DEPTH_INTERVAL = 15
WEBCAM_INDEX = 0

DEPTH_MODEL_NAME = (
    "depth-anything/"
    "Depth-Anything-V2-Metric-Outdoor-Small-hf"
)


print()
print("=" * 65)
print(" AURA VISION ENGINE")
print(" RF-DETR + BYTETRACK + METRIC DEPTH")
print("=" * 65)
print()


# ============================================================
# DEVICE
# ============================================================

if torch.backends.mps.is_available():
    device = torch.device("mps")
    print("Device: Apple Silicon GPU (MPS)")
else:
    device = torch.device("cpu")
    print("Device: CPU")


# ============================================================
# RF-DETR
# ============================================================

print()
print("Loading RF-DETR Small...")

detector = RFDETRSmall()

print("RF-DETR ready.")


# ============================================================
# BYTETRACK
# ============================================================

print("Loading ByteTrack...")

tracker = ByteTrackTracker()

print("ByteTrack ready.")


# ============================================================
# METRIC DEPTH
# ============================================================

print("Loading metric depth model...")

processor = AutoImageProcessor.from_pretrained(
    DEPTH_MODEL_NAME
)

depth_model = AutoModelForDepthEstimation.from_pretrained(
    DEPTH_MODEL_NAME
)

depth_model = depth_model.to(device)
depth_model.eval()

print("Metric depth ready.")


# ============================================================
# CAMERA
# ============================================================

camera = cv2.VideoCapture(WEBCAM_INDEX)

if not camera.isOpened():
    raise RuntimeError("Could not open webcam.")

print()
print("Camera ready.")
print("Press Q to quit.")
print()


# ============================================================
# ANNOTATORS
# ============================================================

box_annotator = sv.BoxAnnotator()
label_annotator = sv.LabelAnnotator()


# ============================================================
# STATE
# ============================================================

frame_count = 0

latest_depth = None


# ============================================================
# HELPER — POSITION
# ============================================================

def get_position(x1, x2, frame_width):

    center_x = (x1 + x2) / 2

    if center_x < frame_width * 0.33:
        return "LEFT"

    elif center_x > frame_width * 0.66:
        return "RIGHT"

    return "CENTER"


# ============================================================
# HELPER — OBJECT DEPTH
# ============================================================

def get_object_distance(depth_map, x1, y1, x2, y2,
                        frame_width, frame_height):

    if depth_map is None:
        return None

    depth_height, depth_width = depth_map.shape

    # Convert original-frame coordinates
    # into depth-map coordinates.
    dx1 = int(x1 / frame_width * depth_width)
    dy1 = int(y1 / frame_height * depth_height)

    dx2 = int(x2 / frame_width * depth_width)
    dy2 = int(y2 / frame_height * depth_height)

    # Clamp coordinates
    dx1 = max(0, min(dx1, depth_width - 1))
    dx2 = max(0, min(dx2, depth_width))

    dy1 = max(0, min(dy1, depth_height - 1))
    dy2 = max(0, min(dy2, depth_height))

    if dx2 <= dx1 or dy2 <= dy1:
        return None

    # Ignore the outer edges of the bounding box.
    # This reduces background contamination.
    width = dx2 - dx1
    height = dy2 - dy1

    inner_x1 = dx1 + int(width * 0.20)
    inner_x2 = dx2 - int(width * 0.20)

    inner_y1 = dy1 + int(height * 0.20)
    inner_y2 = dy2 - int(height * 0.20)

    region = depth_map[
        inner_y1:inner_y2,
        inner_x1:inner_x2
    ]

    if region.size == 0:
        return None

    # Remove invalid values.
    valid = region[
        np.isfinite(region)
        & (region > 0)
    ]

    if len(valid) == 0:
        return None

    # Median is more stable than a single pixel.
    distance = float(np.median(valid))

    return distance


# ============================================================
# MAIN LOOP
# ============================================================

while True:

    success, frame = camera.read()

    if not success:
        print("Camera frame failed.")
        break

    frame_count += 1

    frame_height, frame_width = frame.shape[:2]

    # ========================================================
    # DEPTH
    # ========================================================

    if frame_count % DEPTH_INTERVAL == 0:

        # Use the current frame for metric depth.
        rgb = cv2.cvtColor(
            frame,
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

            outputs = depth_model(**inputs)

        predicted_depth = outputs.predicted_depth

        # Resize depth map back to camera resolution.
        predicted_depth = torch.nn.functional.interpolate(
            predicted_depth.unsqueeze(1),
            size=(frame_height, frame_width),
            mode="bicubic",
            align_corners=False
        )

        latest_depth = (
            predicted_depth[0, 0]
            .detach()
            .cpu()
            .numpy()
        )


    # ========================================================
    # RF-DETR
    # ========================================================

    frame_rgb = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2RGB
    )

    detections = detector.predict(
        frame_rgb,
        threshold=RFDETR_CONFIDENCE
    )


    # ========================================================
    # TRACKING
    # ========================================================

    detections = tracker.update(detections)


    # ========================================================
    # LABELS
    # ========================================================

    labels = []

    for i in range(len(detections)):

        class_id = int(detections.class_id[i])

        confidence = float(
            detections.confidence[i]
        )

        tracker_id = detections.tracker_id[i]

        x1, y1, x2, y2 = (
            detections.xyxy[i]
        )

        x1 = int(x1)
        y1 = int(y1)
        x2 = int(x2)
        y2 = int(y2)

        class_name = COCO_CLASSES[class_id]

        # ----------------------------------------------------
        # POSITION
        # ----------------------------------------------------

        position = get_position(
            x1,
            x2,
            frame_width
        )

        # ----------------------------------------------------
        # DISTANCE
        # ----------------------------------------------------

        distance = get_object_distance(
            latest_depth,
            x1,
            y1,
            x2,
            y2,
            frame_width,
            frame_height
        )

        # ----------------------------------------------------
        # LABEL
        # ----------------------------------------------------

        if distance is not None:

            label = (
                f"{class_name} "
                f"ID:{tracker_id} "
                f"{distance:.1f}m "
                f"{position}"
            )

        else:

            label = (
                f"{class_name} "
                f"ID:{tracker_id} "
                f"{position}"
            )

        labels.append(label)

        # ----------------------------------------------------
        # TERMINAL INFORMATION
        # ----------------------------------------------------

        if distance is not None:

            print(
                f"{class_name:15s} "
                f"ID={tracker_id:<3} "
                f"Distance={distance:5.1f}m "
                f"Position={position}"
            )


    # ========================================================
    # DRAW
    # ========================================================

    annotated = box_annotator.annotate(
        frame.copy(),
        detections
    )

    annotated = label_annotator.annotate(
        annotated,
        detections,
        labels
    )


    # ========================================================
    # HEADER
    # ========================================================

    cv2.putText(
        annotated,
        "AURA | VISION ENGINE",
        (20, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (255, 255, 255),
        2
    )

    cv2.putText(
        annotated,
        "RF-DETR + ByteTrack + Metric Depth",
        (20, 65),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (255, 255, 255),
        1
    )

    cv2.putText(
        annotated,
        "Q = quit",
        (20, annotated.shape[0] - 20),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (255, 255, 255),
        1
    )


    # ========================================================
    # DISPLAY
    # ========================================================

    cv2.imshow(
        "AURA - Vision Engine",
        annotated
    )

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break


# ============================================================
# CLEANUP
# ============================================================

camera.release()
cv2.destroyAllWindows()

print()
print("=" * 65)
print(" AURA VISION ENGINE STOPPED")
print("=" * 65)