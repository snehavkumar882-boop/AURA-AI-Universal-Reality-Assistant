#!/usr/bin/env python3
"""AURA read-only inspector. Changes NOTHING except writing aura_inspection_report.txt.
Usage:  python3 aura_inspect.py            (safe checks)
        python3 aura_inspect.py --live     (also probe running backend on :5000 / :8000)
"""
import hashlib, json, os, re, subprocess, sys, urllib.request
from collections import Counter

ROOT = os.getcwd()
LIVE = "--live" in sys.argv
OUT = []
def say(line=""):
    print(line); OUT.append(line)
def head(t): say(); say("=" * 8 + " " + t + " " + "=" * 8)
def ok(m): say("  [PASS] " + m)
def warn(m): say("  [WARN] " + m)
def fail(m): say("  [FAIL] " + m)
def info(m): say("         " + m)
def sh(cmd, timeout=15):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=ROOT)
        return (r.stdout + r.stderr).strip()
    except Exception as e:
        return "ERR " + str(e)

SKIP_DIRS = {"ac", ".git", "node_modules", "__pycache__", "old", "backups", "backups_final", "models", "data", "database", "logs", "training", "tests", "validation", ".venv", "venv"}
def live_files(exts):
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith("backups")]
        for f in files:
            if f.endswith(exts):
                yield os.path.join(d, f)
def grep(pattern, exts, flags=0):
    rx, hits = re.compile(pattern, flags), []
    for p in live_files(exts):
        try:
            for i, line in enumerate(open(p, errors="ignore"), 1):
                if rx.search(line):
                    hits.append((os.path.relpath(p, ROOT), i, line.strip()[:110]))
        except Exception:
            pass
    return hits

say("AURA INSPECTION REPORT  (read-only)")
say("Project folder: " + ROOT)

head("0. Is this the right folder?")
need = ["backend", "core", "frontend", "launch_aura.sh", "speech", "sign_language"]
missing = [n for n in need if not os.path.exists(os.path.join(ROOT, n))]
if missing: fail("Not the AURA project root. Missing: " + ", ".join(missing) + "  -> cd ~/Desktop/AURA and run again"); open("aura_inspection_report.txt", "w").write("\n".join(OUT)); sys.exit(1)
ok("Looks like the AURA project root")

head("1. Git")
if os.path.isdir(os.path.join(ROOT, ".git")):
    info("branch: " + sh(["git", "rev-parse", "--abbrev-ref", "HEAD"]))
    st = [l for l in sh(["git", "status", "--short"]).splitlines() if l.strip()]
    mod = [l for l in st if not l.startswith("??")]; unt = [l for l in st if l.startswith("??")]
    info("modified: %d   untracked: %d" % (len(mod), len(unt)))
    for l in mod[:20]: info("   " + l)
else: warn("not a git repository: no safety net for reverting")

head("2. Python environment")
py = os.path.join(ROOT, "ac", "bin", "python")
if os.path.exists(py):
    ok("venv found: ac")
    info(sh([py, "--version"]))
    code = ("import importlib.metadata as m\n"
            "for n in ['flask','flask-cors','opencv-python','numpy','torch','transformers','rfdetr','supervision','playwright','pytest','mediapipe','face-recognition']:\n"
            "    try: print(n, m.version(n))\n    except Exception: print(n, 'NOT INSTALLED')\n")
    for l in sh([py, "-c", code]).splitlines(): info("   " + l)
    if "mediapipe NOT INSTALLED" not in sh([py, "-c", code]): warn("mediapipe is installed (handover says it must NOT be)")
else: fail("no ./ac virtual environment")
(ok if os.path.exists("requirements.txt") else warn)("requirements.txt " + ("present" if os.path.exists("requirements.txt") else "missing"))

head("3. Speech: must be ONE engine, backend only")
h = grep(r"speechSynthesis|SpeechSynthesisUtterance", (".js", ".html"))
if h:
    fail("browser speech synthesis used (handover forbids it): %d places" % len(h))
    for f, n, t in h[:12]: info("   %s:%d  %s" % (f, n, t))
else: ok("no browser speechSynthesis in live frontend files")
h = grep(r"AuraTTS\(", (".py",))
info("AuraTTS( instantiations: %d" % len(h))
for f, n, t in h: info("   %s:%d  %s" % (f, n, t))
if len(h) > 2: warn("several AuraTTS objects can talk over each other")
h = grep(r"subprocess.*\bsay\b|\"say\"|'say'", (".py",))
info("direct 'say' calls: %s" % ", ".join("%s:%d" % (f, n) for f, n, _ in h) if h else "direct 'say' calls: none")
tts = os.path.join(ROOT, "speech", "tts.py")
if os.path.exists(tts):
    s = open(tts, errors="ignore").read().lower()
    (ok if "nan" in s else warn)("tts.py " + ("has a NaN guard" if "nan" in s else "has NO NaN guard (can speak 'nan meters')"))
    (ok if re.search(r"8(\.0)?\b.*(dup|same|recent|last)|(dup|same|recent|last).*\b8(\.0)?\b", s) else warn)("duplicate-announcement window (8s) " + ("looks present" if re.search(r"8(\.0)?\b.*(dup|same|recent|last)|(dup|same|recent|last).*\b8(\.0)?\b", s) else "not found by text search"))

head("4. Microphone: must be ONE recognition owner")
h = grep(r"new\s+\(?\s*(window\.)?(webkit)?SpeechRecognition|new SR\b|new SpeechRec", (".js", ".html"))
files = sorted({f for f, _, _ in h})
info("files that create a recognizer: %d" % len(files))
for f, n, t in h: info("   %s:%d  %s" % (f, n, t))
(ok if len(files) <= 1 else fail)("recognition owners: " + str(len(files)) + ("" if len(files) <= 1 else "  (duplicate microphone listeners)"))

head("5. Camera: must be ONE owner")
h = grep(r"cv2\.VideoCapture\(", (".py",))
for f, n, t in h: info("   %s:%d  %s" % (f, n, t))
(ok if len(h) <= 1 else warn)("VideoCapture call sites in live code: %d (test/utility scripts may be fine)" % len(h))

head("6. Known bugs found earlier")
h = grep(r"\\\\r\\\\n", (".py",))
(fail if h else ok)("literal backslash '\\\\r\\\\n' bug (breaks video stream): " + ("FOUND " + ", ".join("%s:%d" % (f, n) for f, n, _ in h) if h else "not present"))
defs = grep(r"def get_latest_frame_bgr", (".py",)); uses = grep(r"get_latest_frame_bgr\(", (".py",))
uses = [u for u in uses if "def " not in u[2]]
if uses and not defs: fail("get_latest_frame_bgr() is called but never defined")
else: ok("get_latest_frame_bgr: " + ("defined" if defs else "not used"))
h = [x for x in grep(r"^\s*import face_recognition\s*$", (".py",)) if x[0].endswith("app.py")]
(warn if h else ok)("face_recognition import in app.py " + ("is unguarded (backend crashes if it fails to install)" if h else "is safe/guarded"))
h = grep(r"pickle\.loads", (".py",))
(warn if h else ok)("pickle.loads (security risk): " + (", ".join("%s:%d" % (f, n) for f, n, _ in h) if h else "none"))

head("7. ISL model + dataset")
clf = os.path.join(ROOT, "sign_language", "isl_classifier.py")
if os.path.exists(clf):
    s = open(clf, errors="ignore").read()
    (ok if "AURA_USE_ISL_MODEL" in s else fail)("saved model auto-load " + ("is opt-in" if "AURA_USE_ISL_MODEL" in s else "is NOT opt-in (unverified model can override rules)"))
for p in ("models/isl_model.pkl", "models/isl_model.pkl.unverified"):
    info("%s: %s" % (p, "exists (%d bytes)" % os.path.getsize(p) if os.path.exists(p) else "absent"))
ds = os.path.join(ROOT, "training", "data", "signs_dataset.json")
if not os.path.exists(ds): warn("training/data/signs_dataset.json not found")
else:
    try:
        data = json.load(open(ds))
        info("top-level type: " + type(data).__name__ + (" keys: " + ", ".join(list(data)[:8]) if isinstance(data, dict) else " length: %d" % len(data)))
        samples = data if isinstance(data, list) else next((v for v in data.values() if isinstance(v, list)), [])
        def flat(x):
            return [y for i in x for y in flat(i)] if isinstance(x, (list, tuple)) else [x]
        labels, dims, seen, dup, prov = Counter(), Counter(), set(), 0, Counter()
        for s in samples:
            if not isinstance(s, dict): continue
            lab = next((s[k] for k in ("label", "sign", "class", "y", "name") if k in s), "?")
            fk = next((k for k in ("landmarks", "features", "x", "vector", "data") if k in s), None)
            vec = [v for v in flat(s[fk]) if isinstance(v, (int, float))] if fk else []
            labels[str(lab)] += 1; dims[len(vec)] += 1
            hsh = hashlib.md5(json.dumps([round(v, 3) for v in vec]).encode()).hexdigest()
            dup += hsh in seen; seen.add(hsh)
            for k in ("source", "provenance", "synthetic", "generated", "real", "recorded_at", "timestamp"):
                if k in s: prov[k] += 1
        info("samples: %d   classes: %d   feature lengths: %s" % (sum(labels.values()), len(labels), dict(dims)))
        info("per class: " + ", ".join("%s=%d" % kv for kv in sorted(labels.items())))
        info("exact-duplicate samples: %d" % dup)
        if prov: info("provenance fields present: " + ", ".join("%s(%d)" % kv for kv in prov.items()))
        else: warn("NO provenance fields: cannot tell real webcam samples from generated ones")
        if labels and max(labels.values()) / max(1, min(labels.values())) > 3: warn("class imbalance > 3x")
        if dup > 0.2 * max(1, sum(labels.values())): warn("many duplicates: data may be generated/augmented, not real recordings")
        if len(dims) > 1: warn("inconsistent feature lengths")
    except Exception as e: fail("could not parse dataset: %s" % e)

head("8. Backend routes defined in app.py")
app = os.path.join(ROOT, "backend", "app.py")
if os.path.exists(app):
    txt = open(app, errors="ignore").read()
    routes = set(re.findall(r'"(/api/[^"]+)"', txt))
    for r in ["/api/health", "/api/aura/state", "/api/aura/voice/command", "/api/aura/navigation/start", "/api/aura/navigation/stop",
              "/api/aura/sign-language/state", "/api/aura/sign-language/video_feed", "/api/aura/sign-language/speak", "/api/aura/start", "/api/aura/stop"]:
        (ok if r in routes else warn)("%s %s" % (r, "defined" if r in routes else "NOT FOUND"))
    info("total /api routes: %d" % len(routes))

head("9. Frontend files")
for f in ["index.html", "dashboard.html", "navigation.html", "communication.html", "js/voice_gateway.js", "js/navigation.js", "js/communication.js", "voice_check.html"]:
    p = os.path.join("frontend", f); info("%-24s %s" % (f, "%d bytes" % os.path.getsize(p) if os.path.exists(p) else "MISSING"))
nav = os.path.join(ROOT, "frontend", "navigation.html")
if os.path.exists(nav): (ok if "voice_gateway.js" in open(nav, errors="ignore").read() else warn)("navigation.html loads voice_gateway.js")

head("10. Launcher and ports")
(ok if os.access("launch_aura.sh", os.X_OK) else warn)("launch_aura.sh " + ("is executable" if os.access("launch_aura.sh", os.X_OK) else "is not executable (chmod +x launch_aura.sh)"))
for port in (5000, 8000):
    out = sh(["lsof", "-nP", "-iTCP:%d" % port, "-sTCP:LISTEN"])
    lines = [l for l in out.splitlines()[1:] if l.strip()]
    if not lines: info("port %d: nothing listening" % port)
    else:
        who = sorted({l.split()[0] for l in lines})
        (fail if "ControlCe" in " ".join(who) else ok)("port %d held by: %s%s" % (port, ", ".join(who), "   <- AirPlay Receiver! turn off in System Settings > General > AirDrop & Handoff" if "ControlCe" in " ".join(who) else ""))

head("11. Live backend probe " + ("(on)" if LIVE else "(off: add --live)"))
if LIVE:
    def get(url, n=300):
        try:
            with urllib.request.urlopen(url, timeout=4) as r: return r.status, r.read(n)
        except Exception as e: return None, str(e)[:80].encode()
    for url in ("http://127.0.0.1:5000/api/health", "http://127.0.0.1:5000/api/aura/state", "http://127.0.0.1:5000/api/aura/sign-language/state", "http://127.0.0.1:8000/index.html"):
        c, b = get(url)
        (ok if c == 200 else fail)("%s -> %s" % (url, c))
        if c == 200 and "state" in url: info("   " + b.decode(errors="ignore").replace("\n", " ")[:160])

head("SUMMARY")
f = sum(1 for l in OUT if "[FAIL]" in l); w = sum(1 for l in OUT if "[WARN]" in l)
say("  FAIL: %d    WARN: %d" % (f, w))
say("  Nothing was changed. Report saved to aura_inspection_report.txt")
open("aura_inspection_report.txt", "w").write("\n".join(OUT))
