import subprocess
import threading
import time
import sys


class AuraTTS:
    """
    AURA Text-to-Speech Engine.
    Provides non-blocking and configurable speech output.
    Maintains an active speaking state to prevent microphone self-hearing.
    """

    def __init__(self, enabled=True, voice=None, rate=185):
        self.enabled = enabled
        self.voice = voice
        self.rate = rate
        self.is_speaking = False
        self._lock = threading.Lock()
        self._current_process = None
        self._epoch = 0

    def speak(self, message, block=False):
        """
        Speak a message aloud.

        Parameters
        ----------
        message : str
            Text string to announce.
        block : bool
            Whether to wait until speech finishes.
        """
        if not message or not self.enabled:
            return

        current_epoch = self._epoch

        def _run_speech():
            with self._lock:
                # If stopped or epoch incremented while waiting for lock, discard message
                if current_epoch != self._epoch:
                    return

                self.is_speaking = True
                try:
                    print(f"[AURA VOICE] {message}")

                    if sys.platform == "darwin":
                        cmd = ["say"]
                        if self.voice:
                            cmd.extend(["-v", self.voice])
                        if self.rate:
                            cmd.extend(["-r", str(self.rate)])
                        cmd.append(message)

                        self._current_process = subprocess.Popen(
                            cmd,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL
                        )
                        self._current_process.wait()
                    else:
                        # Non-macOS fallback (console simulation / quiet output)
                        time.sleep(min(3.0, max(0.5, len(message) * 0.05)))
                except Exception as e:
                    print(f"[AURA TTS ERROR] Failed to speak: {e}")
                finally:
                    self.is_speaking = False
                    self._current_process = None
                    # Short settling period to prevent audio echo into microphone
                    time.sleep(0.35)

        thread = threading.Thread(target=_run_speech, daemon=True)
        thread.start()

        if block:
            thread.join()

    def stop(self):
        """
        Immediately terminate current speech and discard queued speech.
        """
        self._epoch += 1
        if self._current_process and self._current_process.poll() is None:
            try:
                self._current_process.terminate()
            except Exception:
                pass
        self.is_speaking = False


# Global default instance
_default_tts = AuraTTS()


def speak(message, block=False):
    """Convenience function matching aura_vision_engine interface."""
    _default_tts.speak(message, block=block)


def stop():
    """Immediately stop active speech and cancel queued speech."""
    _default_tts.stop()


def is_speaking():
    return _default_tts.is_speaking
