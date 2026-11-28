from collections import deque
import time


class SentenceBuilder:
    """
    Assembles recognized Indian Sign Language (ISL) gestures into phrases and sentences.
    Provides temporal smoothing (anti-jitter), debouncing, and correction controls
    (backspace, space, clear, speak).
    """

    def __init__(self, stability_frames=5, cooldown_seconds=1.2):
        self.stability_frames = stability_frames
        self.cooldown_seconds = cooldown_seconds

        self.history = deque(maxlen=stability_frames)
        self.sentence_tokens = []

        self.last_emitted_sign = None
        self.last_emit_time = 0.0

    def update(self, detected_sign, is_known=True):
        """
        Feed one recognized sign from the current frame into the temporal buffer.

        Parameters
        ----------
        detected_sign : str
        is_known : bool

        Returns
        -------
        str or None:
            Emitted sign if a stable gesture transition occurred, else None.
        """
        if not is_known or detected_sign in ("UNKNOWN", "NONE"):
            self.history.append("UNKNOWN")
            # If hand has moved to unknown/neutral, reset last_emitted_sign to allow future repetitions
            if list(self.history)[-2:].count("UNKNOWN") >= 2:
                self.last_emitted_sign = None
            return None

        now = time.monotonic()
        self.history.append(detected_sign)

        # Require stable gesture across required consecutive frames
        if len(self.history) == self.stability_frames and all(s == detected_sign for s in self.history):
            # Only emit if sign is different from last emitted sign
            # Different gestures can be emitted immediately.
            # The neutral/UNKNOWN transition handles repeated gestures.
            if detected_sign != self.last_emitted_sign:
                now = time.time()
                self._handle_sign_action(detected_sign)
                self.last_emitted_sign = detected_sign
                self.last_emit_time = now
                return detected_sign

        return None

    def _handle_sign_action(self, sign):
        """
        Handle control gestures or append sign to sentence.
        """
        if sign in ("BACKSPACE", "CORRECT"):
            self.backspace()
        elif sign == "CLEAR":
            self.clear()
        elif sign == "SPACE":
            self.add_space()
        elif sign in ("SPEAK", "FINISH"):
            pass  # Trigger for consumer to speak
        else:
            self.sentence_tokens.append(sign)

    def backspace(self):
        """Delete the last recognized token."""
        if self.sentence_tokens:
            return self.sentence_tokens.pop()
        return None

    def add_space(self):
        """Add a space token."""
        if self.sentence_tokens and self.sentence_tokens[-1] != " ":
            self.sentence_tokens.append(" ")

    def clear(self):
        """Clear the assembled sentence buffer."""
        self.sentence_tokens.clear()
        self.history.clear()
        self.last_emitted_sign = None
        self.last_emit_time = 0.0

    def get_sentence(self):
        """
        Convert token buffer into clean sentence text.
        """
        if not self.sentence_tokens:
            return ""

        words = []
        current_word = []

        for token in self.sentence_tokens:
            if token == " ":
                if current_word:
                    words.append("".join(current_word))
                    current_word = []
            elif len(token) == 1:
                # Single character fingerspelling
                current_word.append(token)
            else:
                # Full word token (e.g. HELLO, WATER, YES)
                if current_word:
                    words.append("".join(current_word))
                    current_word = []
                words.append(token)

        if current_word:
            words.append("".join(current_word))

        sentence = " ".join(words).strip()
        return sentence

    def finish_sentence(self):
        """Retrieve complete sentence and reset buffer."""
        text = self.get_sentence()
        self.clear()
        return text
