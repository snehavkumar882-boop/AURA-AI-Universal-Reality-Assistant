import sys

try:
    import speech_recognition as sr
    SR_AVAILABLE = True
except ImportError:
    SR_AVAILABLE = False


class AuraSTT:
    """
    AURA Speech-to-Text Engine.
    Handles microphone capture, ambient calibration, and speech recognition
    with graceful error recovery.
    """

    def __init__(self, energy_threshold=300, dynamic_energy_threshold=True):
        if SR_AVAILABLE:
            self.recognizer = sr.Recognizer()
            self.recognizer.energy_threshold = energy_threshold
            self.recognizer.dynamic_energy_threshold = dynamic_energy_threshold
        else:
            self.recognizer = None

    def listen_from_microphone(self, timeout=5, phrase_time_limit=4):
        """
        Listen to one phrase from the default system microphone.

        Returns
        -------
        str or None:
            Recognized transcript text, or None if no speech / error.
        """
        if not SR_AVAILABLE or self.recognizer is None:
            print("[AURA STT] SpeechRecognition library unavailable.")
            return None

        try:
            with sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.4)
                audio = self.recognizer.listen(
                    source,
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit
                )
        except (sr.WaitTimeoutError, TimeoutError):
            return None
        except (KeyboardInterrupt, SystemExit):
            raise
        except Exception as e:
            # Handle mic unavailable or hardware permission errors without crashing
            print(f"[AURA STT NOTICE] Microphone input unavailable: {e}")
            return None

        return self.recognize_audio(audio)

    def recognize_audio(self, audio_data):
        """
        Convert captured audio into text.
        """
        if audio_data is None or self.recognizer is None:
            return None

        try:
            text = self.recognizer.recognize_google(audio_data)
            return text.lower().strip()
        except sr.UnknownValueError:
            return None
        except sr.RequestError as e:
            print(f"[AURA STT NETWORK] Service error: {e}")
            return None
        except Exception as e:
            print(f"[AURA STT ERROR] {e}")
            return None
