import shutil, subprocess, sys, os, time

P = "frontend/js/voice_gateway.js"
if not os.path.exists(P):
    sys.exit("Run this from ~/Desktop/AURA")

src = open(P).read()
bk = P + ".bak_" + time.strftime("%H%M%S")
shutil.copy(P, bk)
print("Backup:", bk)

start = src.find('case "STOP":')
if start == -1:
    sys.exit('case "STOP": not found. Nothing changed.')
nxt = src.find('case "', start + 12)
if nxt == -1:
    nxt = src.find("default:", start + 12)
if nxt == -1:
    sys.exit("Could not find end of STOP block. Nothing changed.")

new = '''case "STOP": {
        // PATCH: always stop, never trust button text
        try {
          const btn = document.getElementById("toggleNavBtn") ||
                      document.querySelector("[id*='toggleNav'], button[aria-label*='Navigation']");
          if (btn && /stop/i.test(btn.textContent || "")) btn.click();
        } catch (e) {}
        try {
          await fetch("http://127.0.0.1:5000/api/aura/navigation/stop", { method: "POST" });
        } catch (e) { console.error("voice stop failed", e); }
        await say("Navigation stopped.");
        break;
      }
      '''

open(P, "w").write(src[:start] + new + src[nxt:])
print("Patched STOP block.")

# syntax check if node exists
try:
    r = subprocess.run(["node", "--check", P], capture_output=True, text=True)
    if r.returncode != 0:
        shutil.copy(bk, P)
        print("Syntax error, restored original:\n", r.stderr[:500])
        sys.exit(1)
    print("Syntax OK.")
except FileNotFoundError:
    print("node not installed: skipped syntax check.")
print("DONE. Hard refresh Chrome (Cmd+Shift+R) and try saying 'stop'.")
