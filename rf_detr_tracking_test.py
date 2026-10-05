import cv2
import supervision as sv

from rfdetr import RFDETRSmall
from rfdetr.assets.coco_classes import COCO_CLASSES
from trackers import ByteTrackTracker


# ============================================================
# AURA — RF-DETR + BYTETRACK
# Tracking foundation for the new vision engine
# ============================================================

CONFIDENCE_THRESHOLD = 0.50
WEBCAM_INDEX = 0


print()
print("=" * 60)
print(" AURA VISION — RF-DETR + BYTETRACK")
print("=" * 60)
print("Loading model...")
print()


# ------------------------------------------------------------
# MODEL
# ------------------------------------------------------------

model = RFDETRSmall()

print("RF-DETR loaded.")


# ------------------------------------------------------------
# TRACKER
# ------------------------------------------------------------

tracker = ByteTrackTracker()

print("ByteTrack loaded.")
print("Starting camera...")
print()


# ------------------------------------------------------------
# CAMERA
# ------------------------------------------------------------

camera = cv2.VideoCapture(WEBCAM_INDEX)

if not camera.isOpened():
    raise RuntimeError("Could not open webcam.")


# ------------------------------------------------------------
# ANNOTATORS
# ------------------------------------------------------------

box_annotator = sv.BoxAnnotator()
label_annotator = sv.LabelAnnotator()


# ------------------------------------------------------------
# MAIN LOOP
# ------------------------------------------------------------

while True:

    success, frame_bgr = camera.read()

    if not success:
        print("Could not read camera frame.")
        break

    # OpenCV BGR → RGB
    frame_rgb = cv2.cvtColor(
        frame_bgr,
        cv2.COLOR_BGR2RGB
    )

    # --------------------------------------------------------
    # OBJECT DETECTION
    # --------------------------------------------------------

    detections = model.predict(
        frame_rgb,
        threshold=CONFIDENCE_THRESHOLD
    )

    # --------------------------------------------------------
    # OBJECT TRACKING
    # --------------------------------------------------------

    detections = tracker.update(detections)

    # --------------------------------------------------------
    # CREATE LABELS
    # --------------------------------------------------------

    labels = []

    for class_id, confidence, tracker_id in zip(
        detections.class_id,
        detections.confidence,
        detections.tracker_id
    ):

        class_name = COCO_CLASSES[class_id]

        labels.append(
            f"{class_name} | ID {tracker_id} | {confidence:.2f}"
        )

    # --------------------------------------------------------
    # DRAW BOXES
    # --------------------------------------------------------

    annotated_frame = box_annotator.annotate(
        frame_bgr.copy(),
        detections
    )

    # --------------------------------------------------------
    # DRAW LABELS
    # --------------------------------------------------------

    annotated_frame = label_annotator.annotate(
        annotated_frame,
        detections,
        labels
    )

    # --------------------------------------------------------
    # HEADER
    # --------------------------------------------------------

    cv2.putText(
        annotated_frame,
        "AURA | RF-DETR + BYTETRACK",
        (20, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (255, 255, 255),
        2
    )

    cv2.putText(
        annotated_frame,
        f"Tracked objects: {len(detections.class_id)}",
        (20, 70),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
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

    # --------------------------------------------------------
    # DISPLAY
    # --------------------------------------------------------

    cv2.imshow(
        "AURA - RF-DETR + ByteTrack",
        annotated_frame
    )

    # Q = quit
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break


# ------------------------------------------------------------
# CLEANUP
# ------------------------------------------------------------

camera.release()
cv2.destroyAllWindows()

print()
print("Tracking test finished.")