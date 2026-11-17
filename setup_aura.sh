#!/bin/bash
set -e
cd "$(dirname "$0")"

echo "== 1/4 Python 3.11 =="
command -v python3.11 >/dev/null || brew install python@3.11

echo "== 2/4 Virtual env 'ac' =="
[ -d ac ] || python3.11 -m venv ac
source ac/bin/activate
pip install --upgrade pip "setuptools<81" wheel

echo "== 3/4 Core packages (big downloads, be patient) =="
pip install flask flask-cors opencv-python numpy pillow torch torchvision \
            transformers rfdetr supervision pytest

echo "== 4/4 Face login (optional, may fail on Mac: that's OK) =="
brew list cmake >/dev/null 2>&1 || brew install cmake || true
pip install face_recognition || echo ">> face_recognition failed. Face login disabled, AURA still runs."

python - <<'PY'
p = "backend/app.py"
s = open(p).read()
old = "import face_recognition\n"
new = ("try:\n    import face_recognition\nexcept Exception:\n"
       "    face_recognition = None  # face login disabled\n")
if old in s and "face_recognition = None" not in s:
    open(p, "w").write(s.replace(old, new, 1))
    print("patched app.py: face_recognition now optional")
PY

echo "== Done. Starting AURA =="
chmod +x launch_aura.sh
./launch_aura.sh
