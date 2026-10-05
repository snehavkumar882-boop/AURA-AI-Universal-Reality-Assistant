import speech_recognition as sr
import sys


# ============================================================
# AURA VOICE COMMAND SYSTEM
# ============================================================

recognizer = sr.Recognizer()

# Commands AURA understands
COMMANDS = {
    "AROUND": [
        "what's around me",
        "what is around me",
        "what's around",
        "what is around",
        "around me",
    ],

    "AHEAD": [
        "what's ahead",
        "what is ahead",
        "ahead",
        "what's in front of me",
        "what is in front of me",
        "in front of me",
    ],

    "LEFT": [
        "what's on my left",
        "what is on my left",
        "on my left",
        "left",
    ],

    "RIGHT": [
        "what's on my right",
        "what is on my right",
        "on my right",
        "right",
    ],

    "STOP": [
        "stop",
        "stop aura",
        "aura stop",
        "stop now",
        "shutdown",
        "shut down",
        "kill switch",
        "emergency stop",
    ],
}


# ============================================================
# COMMAND DETECTION
# ============================================================

def detect_command(text):

    if not text:
        return "UNKNOWN"

    text = text.lower().strip()

    # Remove wake word
    text = text.replace("aura", "").strip()

    # STOP FIRST
    # This must always have highest priority.
    stop_words = [
        "stop",
        "shutdown",
        "shut down",
        "kill switch",
        "emergency stop",
    ]

    for word in stop_words:
        if word in text:
            return "STOP"

    # Around
    if (
        "what's around me" in text
        or "what is around me" in text
        or "what's around" in text
        or "what is around" in text
        or "around me" in text
    ):
        return "AROUND"

    # Ahead
    if (
        "what's ahead" in text
        or "what is ahead" in text
        or "ahead" in text
        or "in front of me" in text
    ):
        return "AHEAD"

    # Left
    if (
        "what's on my left" in text
        or "what is on my left" in text
        or "on my left" in text
    ):
        return "LEFT"

    # Right
    if (
        "what's on my right" in text
        or "what is on my right" in text
        or "on my right" in text
    ):
        return "RIGHT"

    return "UNKNOWN"


# ============================================================
# MICROPHONE
# ============================================================

def listen():

    with sr.Microphone() as source:

        print()
        print("🎤 AURA LISTENING...")
        print("Say a command or say STOP.")

        try:

            # Short calibration
            recognizer.adjust_for_ambient_noise(
                source,
                duration=0.5
            )

            audio = recognizer.listen(
                source,
                timeout=5,
                phrase_time_limit=4
            )

        except sr.WaitTimeoutError:

            print("⏱️ No speech detected.")
            return None

        except KeyboardInterrupt:

            print()
            print("🛑 KEYBOARD KILL SWITCH")
            return "STOP"

    # ========================================================
    # SPEECH → TEXT
    # ========================================================

    try:

        text = recognizer.recognize_google(audio)

        text = text.lower().strip()

        print(f"📝 Heard: {text}")

        return text

    except sr.UnknownValueError:

        print("❌ Could not understand speech.")
        return None

    except sr.RequestError as e:

        print(f"❌ Speech service error: {e}")
        return None

    except KeyboardInterrupt:

        print()
        print("🛑 KEYBOARD KILL SWITCH")
        return "STOP"


# ============================================================
# AURA MAIN VOICE LOOP
# ============================================================

def main():

    print()
    print("=" * 55)
    print("              AURA VOICE SYSTEM")
    print("=" * 55)

    print()
    print("Commands:")
    print("  • What's around me?")
    print("  • What's ahead?")
    print("  • What's on my left?")
    print("  • What's on my right?")
    print("  • STOP")
    print()
    print("Keyboard:")
    print("  • Ctrl+C = EMERGENCY KILL SWITCH")
    print()
    print("=" * 55)

    while True:

        try:

            text = listen()

            # Nothing heard
            if text is None:
                continue

            # =================================================
            # KILL SWITCH
            # =================================================

            command = detect_command(text)

            print(f"🧠 COMMAND: {command}")

            if command == "STOP":

                print()
                print("=" * 55)
                print("🛑 AURA KILL SWITCH ACTIVATED")
                print("🛑 STOPPING VOICE SYSTEM")
                print("🛑 AURA STOPPED")
                print("=" * 55)
                print()

                break

            # =================================================
            # NORMAL COMMANDS
            # =================================================

            elif command == "AROUND":

                print()
                print("👁️ AURA ACTION:")
                print("Describe everything around the user.")

            elif command == "AHEAD":

                print()
                print("👁️ AURA ACTION:")
                print("Describe objects ahead of the user.")

            elif command == "LEFT":

                print()
                print("👁️ AURA ACTION:")
                print("Describe objects on the left.")

            elif command == "RIGHT":

                print()
                print("👁️ AURA ACTION:")
                print("Describe objects on the right.")

            else:

                print()
                print("❓ AURA does not recognize that command.")

        except KeyboardInterrupt:

            print()
            print()
            print("=" * 55)
            print("🛑 KEYBOARD KILL SWITCH ACTIVATED")
            print("🛑 AURA STOPPED")
            print("=" * 55)
            print()

            break

        except Exception as e:

            print()
            print(f"❌ Voice system error: {e}")
            print()

    print("AURA voice process exited.")
    sys.exit(0)


# ============================================================
# START
# ============================================================

if __name__ == "__main__":
    main()