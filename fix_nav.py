from pathlib import Path
import shutil

p = Path("frontend/js/navigation.js")
s = p.read_text()

backup = Path("frontend/js/navigation.js.claude_backup2")
shutil.copy2(p, backup)

# Add screen-reader-only announcement helper
if "function announceOnly(text)" not in s:
    anchor = "    // Spoken feedback through browser Web Speech API as instant local fallback"

    assert s.count(anchor) == 1, "Speech function location not found."

    helper = '''    // Backend already speaks these messages. Keep browser silent.
    function announceOnly(text) {
        if (!text) return;
        if (liveAriaRegion) liveAriaRegion.textContent = text;
    }

    // Spoken feedback through browser Web Speech API as instant local fallback'''

    s = s.replace(anchor, helper, 1)

# Only silence messages that the backend already speaks
messages = [
    'speakLocally("Starting AURA navigation. Vision engine is activating.");',
    'speakLocally("Stopping AURA navigation. System in standby.");',
    'speakLocally(`Processing query: ${transcript}`);',
    'speakLocally(reply);',
    'speakLocally(data.repeated);'
]

for message in messages:
    if message in s:
        s = s.replace(message, message.replace("speakLocally", "announceOnly"), 1)

# Add tap-to-start without allowing accidental tap-to-stop
if "AURA_TAP_TO_START" not in s:
    anchor = '    toggleNavBtn.addEventListener("click", toggleNavigation);'

    assert s.count(anchor) == 1, "Navigation button listener not found."

    tap = '''    // AURA_TAP_TO_START: tap anywhere outside controls to start only.
    document.addEventListener("click", function (e) {
        if (isNavActive) return;
        if (e.target.closest("button, a, input, textarea, select, kbd, footer")) return;
        toggleNavigation();
    });

'''

    s = s.replace(anchor, tap + anchor, 1)

s = s.replace(
    "AURA Voice Navigation ready. Press Spacebar to start navigation, or press H for shortcuts help.",
    "AURA ready. Tap anywhere or press Space to start. Press H for help."
)

p.write_text(s)

print("Navigation fix applied.")
print(f"Original backup: {backup}")
