import re
import subprocess
import sys
import threading
import time


class AuraTTS:
    DEDUPE_SECONDS = 8.0

    def __init__(self, enabled=True, voice=None, rate=185):
        self.enabled = enabled
        self.voice = voice
        self.rate = rate
        self.is_speaking = False
        self._lock = threading.Lock()
        self._state_lock = threading.Lock()
        self._recent_utterances = {}  # normalized text -> timestamp
        self._current_process = None
        self._epoch = 0

    @staticmethod
    def _clean(message):
        text = str(message).strip()
        # Backstop: sanitize any "nan metres", "nan meters", "nan m", "nan"
        text = re.sub(r"\bnan\s*(metres?|meters?|m)?\b(?:\s*away)?", "nearby", text, flags=re.I)
        text = re.sub(r"\bnan\b", "nearby", text, flags=re.I)
        return re.sub(r"\s+", " ", text).strip()

    def speak(self, message, block=False):
        if not message or not self.enabled:
            return
        text = self._clean(message)
        if not text:
            return
        now = time.time()
        with self._state_lock:
            # Prune entries older than DEDUPE_SECONDS
            cutoff = now - self.DEDUPE_SECONDS
            self._recent_utterances = {k: v for k, v in self._recent_utterances.items() if v > cutoff}

            if text in self._recent_utterances and (now - self._recent_utterances[text]) < self.DEDUPE_SECONDS:
                return
            self._recent_utterances[text] = now
            current_epoch = self._epoch

        def _run_speech():
            with self._lock:
                if current_epoch != self._epoch:
                    return
                self.is_speaking = True
                try:
                    print(f"[AURA VOICE] {text}")
                    if sys.platform == "darwin":
                        cmd = ["say"]
                        if self.voice:
                            cmd.extend(["-v", self.voice])
                        if self.rate:
                            cmd.extend(["-r", str(self.rate)])
                        cmd.append(text)
                        self._current_process = subprocess.Popen(
                            cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                        )
                        self._current_process.wait()
                    else:
                        time.sleep(min(3.0, max(0.5, len(text) * 0.05)))
                except Exception as e:
                    print(f"[AURA TTS ERROR] Failed to speak: {e}")
                finally:
                    self._current_process = None
                    time.sleep(0.6)
                    self.is_speaking = False

        thread = threading.Thread(target=_run_speech, daemon=True)
        thread.start()
        if block:
            thread.join()

    def stop(self):
        self._epoch += 1
        proc = self._current_process
        if proc and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass
        self.is_speaking = False


_default_tts = AuraTTS()


def speak(message, block=False):
    _default_tts.speak(message, block=block)


def stop():
    _default_tts.stop()


def is_speaking():
    return _default_tts.is_speaking
