import pytest
from core.tracker import ByteTrackManager


def test_bytetrack_identity_maintenance():
    tracker = ByteTrackManager()

    # Frame 1 detections
    detections_f1 = [
        {"class_id": 0, "class_name": "person", "confidence": 0.90, "bbox": (100, 100, 200, 250)},
        {"class_id": 56, "class_name": "chair", "confidence": 0.85, "bbox": (400, 300, 480, 450)}
    ]

    tracked_f1 = tracker.update(detections_f1)
    assert len(tracked_f1) >= 1

    initial_person_id = None
    for obj in tracked_f1:
        if obj["class_name"] == "person":
            initial_person_id = obj["id"]
            break

    assert initial_person_id is not None

    # Frame 2 detections (slightly shifted person position simulating movement)
    detections_f2 = [
        {"class_id": 0, "class_name": "person", "confidence": 0.92, "bbox": (105, 102, 205, 252)},
        {"class_id": 56, "class_name": "chair", "confidence": 0.84, "bbox": (400, 300, 480, 450)}
    ]

    tracked_f2 = tracker.update(detections_f2)
    person_f2 = next((o for o in tracked_f2 if o["class_name"] == "person"), None)

    assert person_f2 is not None
    # Identity must be preserved across frames
    assert person_f2["id"] == initial_person_id
