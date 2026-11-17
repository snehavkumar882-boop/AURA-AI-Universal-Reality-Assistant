# ============================================================
# AURA INDIAN SIGN LANGUAGE (ISL) TEXT-TO-SIGN TRANSLATOR
# ============================================================

# Bounded dictionary of verified ISL signs and fingerspelling configurations
ISL_DICTIONARY = {
    "WORDS": {
        "HELLO": {
            "token": "HELLO",
            "type": "word",
            "description": "Open flat palm facing forward with all five fingers extended.",
            "finger_states": {"thumb": True, "index": True, "middle": True, "ring": True, "pinky": True},
            "motion": "Stationary open hand or gentle greeting oscillation.",
            "supported": True
        },
        "YES": {
            "token": "YES",
            "type": "word",
            "description": "Thumbs-up gesture: closed fist with thumb pointing vertically upward.",
            "finger_states": {"thumb": True, "index": False, "middle": False, "ring": False, "pinky": False},
            "motion": "Slight vertical nodding motion of the upright thumb.",
            "supported": True
        },
        "NO": {
            "token": "NO",
            "type": "word",
            "description": "Index finger extended vertically, wagging side to side.",
            "finger_states": {"thumb": False, "index": True, "middle": False, "ring": False, "pinky": False},
            "motion": "Lateral side-to-side waving.",
            "supported": True
        },
        "STOP": {
            "token": "STOP",
            "type": "word",
            "description": "Vertical open palm pushed directly outward toward the observer.",
            "finger_states": {"thumb": False, "index": True, "middle": True, "ring": True, "pinky": True},
            "motion": "Firm forward extension.",
            "supported": True
        },
        "WATER": {
            "token": "WATER",
            "type": "word",
            "description": "W-shape gesture formed by extending index, middle, and ring fingers.",
            "finger_states": {"thumb": False, "index": True, "middle": True, "ring": True, "pinky": False},
            "motion": "Tapped lightly twice near the chin.",
            "supported": True
        },
        "HELP": {
            "token": "HELP",
            "type": "word",
            "description": "Open horizontal palm supporting a closed fist with thumb up.",
            "finger_states": {"thumb": True, "index": False, "middle": False, "ring": False, "pinky": False},
            "motion": "Both hands moving upward together.",
            "supported": True
        },
        "OK": {
            "token": "OK",
            "type": "word",
            "description": "Index and thumb fingertips touching in an O-ring with remaining three fingers upright.",
            "finger_states": {"thumb": False, "index": False, "middle": True, "ring": True, "pinky": True},
            "motion": "Held steady facing forward.",
            "supported": True
        }
    },
    "ALPHABET": {
        "A": {"token": "A", "type": "letter", "description": "Fist with thumb resting upright beside index MCP.", "supported": True},
        "B": {"token": "B", "type": "letter", "description": "Four fingers upright with thumb folded across palm.", "supported": True},
        "C": {"token": "C", "type": "letter", "description": "Curved hand forming a C silhouette.", "supported": True},
        "D": {"token": "D", "type": "letter", "description": "Index finger pointing up, thumb and other fingers forming a base loop.", "supported": True},
        "E": {"token": "E", "type": "letter", "description": "All fingers curved inward toward palm, thumb tucked underneath.", "supported": True},
        "F": {"token": "F", "type": "letter", "description": "Index and thumb tips touching, three other fingers spread upright.", "supported": True},
        "G": {"token": "G", "type": "letter", "description": "Index finger and thumb extended horizontally parallel.", "supported": True},
        "H": {"token": "H", "type": "letter", "description": "Index and middle fingers extended horizontally together.", "supported": True},
        "I": {"token": "I", "type": "letter", "description": "Pinky extended straight up, other fingers curled into fist.", "supported": True},
        "J": {"token": "J", "type": "letter", "description": "Pinky extended drawing a J curve in the air.", "supported": True},
        "K": {"token": "K", "type": "letter", "description": "Index upright, middle pointing forward, thumb between them.", "supported": True},
        "L": {"token": "L", "type": "letter", "description": "Index finger upright and thumb extended at 90 degrees forming an L.", "supported": True},
        "M": {"token": "M", "type": "letter", "description": "Three fingers folded over thumb.", "supported": True},
        "N": {"token": "N", "type": "letter", "description": "Two fingers folded over thumb.", "supported": True},
        "O": {"token": "O", "type": "letter", "description": "All fingertips meeting thumb forming an O shape.", "supported": True},
        "P": {"token": "P", "type": "letter", "description": "K shape inverted pointing downward.", "supported": True},
        "Q": {"token": "Q", "type": "letter", "description": "G shape pointing downward.", "supported": True},
        "R": {"token": "R", "type": "letter", "description": "Index and middle fingers crossed.", "supported": True},
        "S": {"token": "S", "type": "letter", "description": "Tight fist with thumb folded across front of fingers.", "supported": True},
        "T": {"token": "T", "type": "letter", "description": "Thumb tucked between index and middle fingers of fist.", "supported": True},
        "U": {"token": "U", "type": "letter", "description": "Index and middle fingers extended upright side-by-side.", "supported": True},
        "V": {"token": "V", "type": "letter", "description": "Index and middle fingers extended upright in a V shape.", "supported": True},
        "W": {"token": "W", "type": "letter", "description": "Index, middle, and ring fingers extended upright.", "supported": True},
        "X": {"token": "X", "type": "letter", "description": "Index finger hooked into a curve.", "supported": True},
        "Y": {"token": "Y", "type": "letter", "description": "Thumb and pinky extended outward, middle three curled.", "supported": True},
        "Z": {"token": "Z", "type": "letter", "description": "Index finger tracing a Z pattern in the air.", "supported": True}
    }
}


def convert_text_to_sign(text):
    """
    Translate English text into an Indian Sign Language (ISL) sequence.
    Matches verified core words first, then decomposes remaining words
    into ISL fingerspelling letters. Explicitly identifies any unsupported tokens.

    Parameters
    ----------
    text : str

    Returns
    -------
    dict:
        {
            "success": bool,
            "input_text": str,
            "sign_language": "Indian Sign Language (ISL)",
            "tokens": list of dict,
            "unsupported_tokens": list of str,
            "total_tokens": int
        }
    """
    if not text:
        return {
            "success": False,
            "input_text": "",
            "sign_language": "Indian Sign Language (ISL)",
            "tokens": [],
            "unsupported_tokens": [],
            "total_tokens": 0
        }

    tokens = []
    unsupported = []

    words = text.strip().upper().split()

    for word in words:
        clean_word = "".join(c for c in word if c.isalnum())
        if not clean_word:
            continue

        # 1. Match whole word from verified ISL vocabulary
        if clean_word in ISL_DICTIONARY["WORDS"]:
            tokens.append(ISL_DICTIONARY["WORDS"][clean_word])
        else:
            # 2. Decompose into fingerspelling letters
            for char in clean_word:
                if char in ISL_DICTIONARY["ALPHABET"]:
                    tokens.append(ISL_DICTIONARY["ALPHABET"][char])
                else:
                    unsupported.append(char)
                    tokens.append({
                        "token": char,
                        "type": "unsupported",
                        "description": "Character not supported in ISL fingerspelling standard.",
                        "supported": False
                    })

    return {
        "success": True,
        "input_text": text,
        "sign_language": "Indian Sign Language (ISL)",
        "tokens": tokens,
        "unsupported_tokens": list(set(unsupported)),
        "total_tokens": len(tokens)
    }
