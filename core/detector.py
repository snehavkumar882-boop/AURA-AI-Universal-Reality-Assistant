import cv2
import numpy as np

try:
    from rfdetr import RFDETRSmall
    from rfdetr.assets.coco_classes import COCO_CLASSES
    RFDETR_AVAILABLE = True
except Exception:
    RFDETR_AVAILABLE = False
    COCO_CLASSES = [f"class_{i}" for i in range(80)]

from .config import DETECTION_CONFIDENCE


class RFDETRDetector:
    """
    Object detector powered by RF-DETR Small.
    Preserves RF-DETR as AURA's active detector stack.
    """

    def __init__(self, confidence=DETECTION_CONFIDENCE, model=None):
        self.confidence = confidence
        self.model = model

        if self.model is None and RFDETR_AVAILABLE:
            try:
                self.model = RFDETRSmall()
            except Exception as e:
                # Log warning if model weights download is sandboxed/offline
                print(f"[AURA DETECTOR WARNING] RF-DETR initialization deferred: {e}")
                self.model = None

    def detect(self, frame_bgr):
        """
        Run RF-DETR detection on an OpenCV BGR frame.

        Parameters
        ----------
        frame_bgr : np.ndarray
            OpenCV BGR image.

        Returns
        -------
        list of dict:
            [
                {
                    "class_id": int,
                    "class_name": str,
                    "confidence": float,
                    "bbox": (int, int, int, int)
                }
            ]
        """
        if frame_bgr is None or self.model is None:
            return []

        # Convert OpenCV BGR -> RGB for RF-DETR
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)

        try:
            detections = self.model.predict(frame_rgb, threshold=self.confidence)
        except Exception as e:
            print(f"[AURA DETECTOR ERROR] Inference failed: {e}")
            return []

        results = []
        if hasattr(detections, "xyxy") and len(detections.xyxy) > 0:
            for i in range(len(detections.xyxy)):
                x1, y1, x2, y2 = map(int, detections.xyxy[i])
                conf = float(detections.confidence[i])
                class_id = int(detections.class_id[i])
                class_name = (
                    COCO_CLASSES[class_id]
                    if 0 <= class_id < len(COCO_CLASSES)
                    else "obstacle"
                )

                results.append({
                    "class_id": class_id,
                    "class_name": class_name,
                    "confidence": conf,
                    "bbox": (x1, y1, x2, y2)
                })

        return results


# Backward compatibility alias
ObjectDetector = RFDETRDetector