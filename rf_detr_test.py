import cv2
import supervision as sv

from rfdetr import RFDETRSmall
from rfdetr.assets.coco_classes import COCO_CLASSES


# ============================================================
# AURA — RF-DETR OBJECT DETECTION TEST
# ============================================================

CONFIDENCE_THRESHOLD = 0.50
WEBCAM_INDEX = 0


print()
print("=" * 60)
print(" AURA VISION — RF-DETR")
print("=" * 60)
print("Loading RF-DETR Small...")
print()


# Load pretrained RF-DETR Small
model = RFDETRSmall()

print("RF-DETR loaded successfully.")
print("Starting camera...")
print()


# Open Mac camera
camera = cv2.VideoCapture(WEBCAM_INDEX)

if not camera.isOpened():
    raise RuntimeError(
        f"Could not open webcam {WEBCAM_INDEX}"
    )


# Detection annotators
box_annotator = sv.BoxAnnotator()
label_annotator = sv.LabelAnnotator()


while True:

    success, frame_bgr = camera.read()

    if not success:
        print("Could not read frame.")
        break

    # OpenCV uses BGR.
    # RF-DETR expects RGB.
    frame_rgb = cv2.cvtColor(
        frame_bgr,
        cv2.COLOR_BGR2RGB
    )

    # Run RF-DETR
    detections = model.predict(
        frame_rgb,
        threshold=CONFIDENCE_THRESHOLD
    )

    # Create labels
    labels = []

    for class_id, confidence in zip(
        detections.class_id,
        detections.confidence
    ):

        class_name = COCO_CLASSES[class_id]

        labels.append(
            f"{class_name} {confidence:.2f}"
        )

    # Draw boxes
    annotated_frame = box_annotator.annotate(
        frame_bgr.copy(),
        detections
    )

    # Draw labels
    annotated_frame = label_annotator.annotate(
        annotated_frame,
        detections,
        labels
    )

    # Header
    cv2.putText(
        annotated_frame,
        "AURA | RF-DETR",
        (20, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.9,
        (255, 255, 255),
        2
    )

    cv2.putText(
        annotated_frame,
        f"Objects detected: {len(detections.class_id)}",
        (20, 70),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 255, 255),
        2
    )

    cv2.putText(
        annotated_frame,
        "Press Q to quit",
        (20, annotated_frame.shape[0] - 20),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (255, 255, 255),
        1
    )

    # Display
    cv2.imshow(
        "AURA - RF-DETR Vision",
        annotated_frame
    )

    # Q = quit
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break


# Cleanup
camera.release()
cv2.destroyAllWindows()

print()
print("RF-DETR camera test ended.")