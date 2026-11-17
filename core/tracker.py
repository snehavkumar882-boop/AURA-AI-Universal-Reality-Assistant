import numpy as np
import supervision as sv

try:
    from trackers import ByteTrackTracker as ExternalByteTrack
except Exception:
    ExternalByteTrack = None


class ByteTrackManager:
    """
    ByteTrack tracker integration for AURA.
    Manages track identities, trajectory history, and track status.
    """

    def __init__(self, track_activation_threshold=0.25, lost_track_buffer=30, minimum_matching_threshold=0.8):
        self.tracker = sv.ByteTrack(
            track_activation_threshold=track_activation_threshold,
            lost_track_buffer=lost_track_buffer,
            minimum_matching_threshold=minimum_matching_threshold
        )
        self.tracks = {}  # track_id -> track metadata
        self.history = {}  # track_id -> list of centers

    def update_from_detections_object(self, detections):
        """
        Update tracker with a supervision.Detections object.
        """
        if detections is None or len(detections) == 0:
            detections = sv.Detections.empty()

        tracked = self.tracker.update_with_detections(detections)
        return tracked

    def update(self, detections):
        """
        Update tracked objects.
        Accepts:
            List of dict detections:
            [
                {
                    "class_id": 0,
                    "class_name": "person",
                    "confidence": 0.91,
                    "bbox": (x1, y1, x2, y2)
                }
            ]

        Returns:
            List of tracked dict objects:
            [
                {
                    "id": 1,
                    "class_id": 0,
                    "class_name": "person",
                    "confidence": 0.91,
                    "bbox": (x1, y1, x2, y2),
                    "center": (cx, cy)
                }
            ]
        """
        if not detections:
            try:
                self.tracker.update_with_detections(sv.Detections.empty())
            except Exception:
                pass
            return []

        # Convert list of dicts to supervision.Detections
        xyxy = []
        confidence = []
        class_id = []
        class_names = []

        for d in detections:
            xyxy.append(d["bbox"])
            confidence.append(d.get("confidence", 1.0))
            class_id.append(d.get("class_id", 0))
            class_names.append(d.get("class_name", "object"))

        sv_detections = sv.Detections(
            xyxy=np.array(xyxy, dtype=float),
            confidence=np.array(confidence, dtype=float),
            class_id=np.array(class_id, dtype=int)
        )

        tracked = self.tracker.update_with_detections(sv_detections)

        results = []
        if hasattr(tracked, "tracker_id") and tracked.tracker_id is not None:
            for i in range(len(tracked.xyxy)):
                t_id = tracked.tracker_id[i]
                if t_id is None:
                    continue
                t_id = int(t_id)

                box = tuple(map(int, tracked.xyxy[i]))
                cx = (box[0] + box[2]) // 2
                cy = (box[1] + box[3]) // 2
                cid = int(tracked.class_id[i])
                cname = class_names[i] if i < len(class_names) else f"object_{cid}"
                conf = float(tracked.confidence[i]) if tracked.confidence is not None else 1.0

                if t_id not in self.history:
                    self.history[t_id] = []
                self.history[t_id].append((cx, cy))
                if len(self.history[t_id]) > 30:
                    self.history[t_id].pop(0)

                obj_record = {
                    "id": t_id,
                    "class_id": cid,
                    "class_name": cname,
                    "confidence": conf,
                    "bbox": box,
                    "center": (cx, cy),
                    "previous_center": self.history[t_id][-2] if len(self.history[t_id]) > 1 else (cx, cy)
                }
                self.tracks[t_id] = obj_record
                results.append(obj_record)

        return results

    def clear_track(self, track_id):
        self.tracks.pop(track_id, None)
        self.history.pop(track_id, None)


# Backward compatibility alias
ObjectTracker = ByteTrackManager