import re, shutil, subprocess, sys, os, time

P = "frontend/js/voice_gateway.js"
if not os.path.exists(P):
    sys.exit("Run this from ~/Desktop/AURA")
src = open(P).read()
if "PATCH_FUZZY_COMMANDS" in src:
    sys.exit("Already patched.")

bk = P + ".bak_cmds_" + time.strftime("%H%M%S")
shutil.copy(P, bk)
print("Backup:", bk)

lines = src.split("\n")
idx = next((i for i, l in enumerate(lines) if 'return "STOP"' in l and ".test(" in l), None)
if idx is None:
    sys.exit("Could not find the classifier line. Nothing changed.")
var = re.search(r"\.test\((\w+)\)", lines[idx]).group(1)
indent = re.match(r"\s*", lines[idx]).group(0)

returned = set(re.findall(r'return\s+"([A-Z_]+)"', src))
cased = set(re.findall(r'case\s+"([A-Z_]+)"', src))
names = sorted(returned & cased) or sorted(returned)
print("Intents found:", ", ".join(names))

def pick(keys):
    for n in names:
        if any(k in n for k in keys):
            return n
    return None

rules = [
    (pick(["AHEAD", "DESCRIBE", "SURROUND", "SCENE", "WHAT", "LOOK"]),
     r"\b(what'?s|what is|whats|watts|what was)\s+(ahead|a head|the head|in front|around)\b|\b(ahead|a head|the head|surroundings?|around me|in front of me)\b|\bdescribe\b"),
    (pick(["REPEAT"]),
     r"\b(repeat|say that again|say again|again|what did you say|come again)\b"),
    (pick(["HELP"]),
     r"\b(help|commands?|what can (i|you) (say|do))\b"),
]

new = [indent + "// PATCH_FUZZY_COMMANDS: tolerate speech-recognition mishearings"]
for name, rx in rules:
    if name:
        new.append(indent + "if (/%s/.test(%s)) return \"%s\";" % (rx, var, name))
        print("Mapped ->", name)
    else:
        print("No intent found for one rule (skipped)")
lines[idx:idx] = new
open(P, "w").write("\n".join(lines))

try:
    r = subprocess.run(["node", "--check", P], capture_output=True, text=True)
    if r.returncode != 0:
        shutil.copy(bk, P)
        sys.exit("Syntax error, restored original:\n" + r.stderr[:400])
    print("Syntax OK.")
except FileNotFoundError:
    print("node not installed: syntax check skipped.")
print("DONE. Restart AURA, hard refresh Chrome (Cmd+Shift+R).")
