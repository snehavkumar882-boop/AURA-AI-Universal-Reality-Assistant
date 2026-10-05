import math


class ObjectTracker:
    def __init__(self, max_distance=80, max_missing=15):
        self.next_id = 1

        self.objects = {}
        self.max_distance = max_distance
        self.max_missing = max_missing

    def _center(self, bbox):
        x1, y1, x2, y2 = bbox

        cx = (x1 + x2) // 2
        cy = (y1 + y2) // 2

        return cx, cy

    def _distance(self, point1, point2):
        return math.sqrt(
            (point1[0] - point2[0]) ** 2 +
            (point1[1] - point2[1]) ** 2
        )

    def update(self, detections):
        """
        Update tracked objects using YOLO detections.

        detections format:

        [
            {
                "class_id": 0,
                "class_name": "person",
                "confidence": 0.91,
                "bbox": (x1, y1, x2, y2)
            }
        ]

        Returns:

        [
            {
                "id": 1,
                "class_id": 0,
                "class_name": "person",
                "confidence": 0.91,
                "bbox": (...),
                "center": (...),
                "missing": 0
            }
        ]
        """

        updated_objects = {}

        used_track_ids = set()

        for detection in detections:

            bbox = detection["bbox"]
            class_id = detection["class_id"]
            center = self._center(bbox)

            best_id = None
            best_distance = float("inf")

            # Find the closest existing object
            for track_id, obj in self.objects.items():

                if track_id in used_track_ids:
                    continue

                # Don't match different object classes
                if obj["class_id"] != class_id:
                    continue

                distance = self._distance(
                    center,
                    obj["center"]
                )

                if distance < best_distance:
                    best_distance = distance
                    best_id = track_id

            # Existing object
            if best_id is not None and best_distance <= self.max_distance:

                previous = self.objects[best_id]

                updated_objects[best_id] = {
                    "id": best_id,
                    "class_id": class_id,
                    "class_name": detection["class_name"],
                    "confidence": detection["confidence"],
                    "bbox": bbox,
                    "center": center,
                    "previous_center": previous["center"],
                    "missing": 0
                }

                used_track_ids.add(best_id)

            # New object
            else:

                new_id = self.next_id
                self.next_id += 1

                updated_objects[new_id] = {
                    "id": new_id,
                    "class_id": class_id,
                    "class_name": detection["class_name"],
                    "confidence": detection["confidence"],
                    "bbox": bbox,
                    "center": center,
                    "previous_center": center,
                    "missing": 0
                }

                used_track_ids.add(new_id)

        # Keep temporarily missing objects
        for track_id, obj in self.objects.items():

            if track_id not in updated_objects:

                missing_count = obj["missing"] + 1

                if missing_count <= self.max_missing:

                    updated_objects[track_id] = {
                        **obj,
                        "missing": missing_count
                    }

        self.objects = updated_objects

        return list(self.objects.values())