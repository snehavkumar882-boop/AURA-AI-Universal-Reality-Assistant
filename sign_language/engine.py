import cv2
import numpy as np

from .hand_detector import HandDetector
from .isl_classifier import ISLClassifier
from .sentence_builder import SentenceBuilder
from speech.tts import speak


class SignLanguageEngine:
    """
    Complete Indian Sign Language (ISL) Communication Pipeline for AURA.

    Pipeline:
    Camera Frame -> Hand Detection -> Landmark Extraction -> ISL Classifier ->
    Temporal Debouncing -> Sentence Assembly -> TTS Voice Output
    """

    def __init__(
        self,
        confidence_threshold=0.65,
        stability_frames=5,
        tts_enabled=True,
        model_path=None
    ):
        self.detector = HandDetector()
        self.classifier = ISLClassifier(
            confidence_threshold=confidence_threshold,
            model_path=model_path
        )
        self.builder = SentenceBuilder(stability_frames=stability_frames)
        self.tts_enabled = tts_enabled

        self.latest_sign = "NONE"
        self.latest_confidence = 0.0
        self.hand_detected = False
        self.status = "NO_HAND_DETECTED"
        self.last_spoken_sentence = ""

    def process_frame(self, frame_bgr, annotate=True):
        """
        Process a single video frame.

        Parameters
        ----------
        frame_bgr : np.ndarray
        annotate : bool

        Returns
        -------
        tuple: (annotated_frame, sign_info, current_sentence)
        """
        if frame_bgr is None:
            self.status = "CAMERA_UNAVAILABLE"
            self.hand_detected = False
            self.latest_sign = "NONE"
            self.latest_confidence = 0.0
            return None, self.get_state(), ""

        hand_data = self.detector.detect_hand(frame_bgr)
        annotated_frame = frame_bgr.copy() if annotate else frame_bgr

        if hand_data is not None:
            self.hand_detected = True
            landmarks = hand_data["landmarks"]

            # Classify ISL gesture
            pred = self.classifier.classify(landmarks)
            sign = pred["sign"]
            conf = pred["confidence"]
            is_known = pred["is_known"]

            self.latest_sign = sign
            self.latest_confidence = conf

            if is_known and conf >= self.classifier.confidence_threshold:
                self.status = "HAND_DETECTED"
                emitted = self.builder.update(sign, is_known=True)
                # Optional speak command on FINISH/SPEAK gesture
                if emitted in ("SPEAK", "FINISH") and self.tts_enabled:
                    text = self.builder.get_sentence()
                    if text and text != self.last_spoken_sentence:
                        self.last_spoken_sentence = text
                        speak(f"Sign language says: {text}")
            elif sign == "UNKNOWN" or not is_known:
                self.status = "UNKNOWN_GESTURE"
                self.builder.update("UNKNOWN", is_known=False)
            else:
                self.status = "LOW_CONFIDENCE"
                self.builder.update("UNKNOWN", is_known=False)

            if annotate:
                annotated_frame = self.detector.draw_landmarks(annotated_frame, hand_data)
                x1, y1 = hand_data["bbox"][:2]
                label = f"ISL: {sign} ({conf*100:.0f}%) [{self.status}]"
                color = (0, 255, 0) if is_known else (0, 165, 255)
                cv2.putText(
                    annotated_frame,
                    label,
                    (x1, max(30, y1 - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    color,
                    2
                )
        else:
            self.hand_detected = False
            self.latest_sign = "NONE"
            self.latest_confidence = 0.0
            self.status = "NO_HAND_DETECTED"
            self.builder.update("UNKNOWN", is_known=False)

        current_sentence = self.builder.get_sentence()

        if annotate:
            # Draw sentence banner at bottom of frame
            h, w = annotated_frame.shape[:2]
            cv2.rectangle(annotated_frame, (0, h - 50), (w, h), (20, 24, 32), -1)
            display_text = f"ISL Text: {current_sentence}" if current_sentence else f"Status: {self.status.replace('_', ' ')}"
            cv2.putText(
                annotated_frame,
                display_text,
                (20, h - 18),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2
            )

        sign_info = self.get_state()
        return annotated_frame, sign_info, current_sentence

    def get_state(self):
        """
        Return JSON-serializable status payload for AURA API & UI.
        """
        return {
            "sign_language": "Indian Sign Language (ISL)",
            "mode": "Isolated Sign & Fingerspelling",
            "hand_detected": self.hand_detected,
            "status": self.status,
            "current_sign": self.latest_sign,
            "confidence": round(self.latest_confidence, 2),
            "sentence": self.builder.get_sentence(),
            "continuous_translation_supported": False,
            "methodology": "Rule-based geometric heuristics on synthetic contour landmarks (academic prototype; not validated anatomical landmarks)",
            "supported_signs": [
                "HELLO", "YES", "STOP", "WATER", "OK",
                "POINTING", "V", "L", "Y", "FIST", "C", "I LOVE YOU"
            ]
        }

    def clear(self):
        self.builder.clear()
        self.latest_sign = "NONE"
        self.latest_confidence = 0.0
        self.status = "NO_HAND_DETECTED"
        self.last_spoken_sentence = ""

    def speak_sentence(self):
        sentence = self.builder.get_sentence().strip()
        if not sentence:
            return ""
        self.last_spoken_sentence = sentence
        if self.tts_enabled:
            speak(f"Sign language says: {sentence}")
        return sentence
