(function () {
  "use strict";
  const API = "http://127.0.0.1:5000";
  const MODE_KEY = "aura_user_mode";
  const norm = s => String(s || "").toLowerCase().replace(/[^a-z0-9' ]/g, " ").replace(/\s+/g, " ").trim();

  function classify(text) {
    const t = norm(text);
    if (/\b(deaf|hearing|mute|dumb|speech|speak|speaking|sign)\b/.test(t)) return "deaf";
    if (/(can'?t|cannot|unable to|don'?t) see/.test(t)) return "blind";
    if (/\bnot\b/.test(t)) return "normal";
    if (/\b(visual|visually|visually impaired|blind|vision|yes|yeah|yep)\b/.test(t)) return "blind";
    if (/\b(no|nope|normal|fine|sighted)\b/.test(t)) return "normal";
    return null;
  }

  const WAKE = /\b(?:hey |ok |okay |hi )?(?:aura|aurora|arora|ora|ara)\b/;
  const KNOWN = /\b(what|ahead|repeat|help|left|right|around|status|describe|front)\b/;

  function afterWake(text) {
    const t = norm(text), m = WAKE.exec(t);
    return m ? t.slice(m.index + m[0].length).trim() : null;
  }

  function hasRun(a, b, n) {
    const s = " " + b.join(" ") + " ";
    if (a.length < n) return false;
    for (let i = 0; i + n <= a.length; i++) {
      if (s.includes(" " + a.slice(i, i + n).join(" ") + " ")) return true;
    }
    return false;
  }

  function pageIntent(cmd) {
    const c = norm(cmd);
    if (/\b(change mode|reset mode|switch mode)\b/.test(c)) return "MODE_RESET";
    if (/\b(open|go to|take me to|switch to)\b.*\b(sign language|communication)\b/.test(c)) return "OPEN_COMM";
    if (/\b(open|go to|take me to)\b.*\b(dashboard|settings)\b/.test(c)) return "OPEN_DASH";
    if (/\b(open|go to|take me to)\b.*\b(home|portal|main menu)\b/.test(c)) return "OPEN_HOME";
    if (/\b(open|show|toggle)\s+camera\b|\bstart\s+(camera|navigation)\b|\b(start|begin|activate)\b/.test(c)) return "START";
    // PATCH_FUZZY_COMMANDS: tolerate speech-recognition mishearings
    if (/\b(close|hide)\s+camera\b|\bstop\s+(camera|navigation)\b|\b(stop|halt|pause|shut|emergency)\b/.test(c)) return "STOP";
    if (/\bcamera\b/.test(c)) return "CAMERA";
    return "BACKEND";
  }

  // ---- ONE VOICE: window.speechSynthesis must NEVER be used. Backend AuraTTS only ----
  let backendOK = true;
  if (window.speechSynthesis) {
    try {
      window.speechSynthesis.cancel();
      window.speechSynthesis.speak = function () {
        console.warn("[AURA] Browser speechSynthesis is disabled. Backend AuraTTS is the sole voice engine.");
      };
    } catch (_) {}
  }

  const sleep = ms => new Promise(r => setTimeout(r, Math.max(0, ms)));
  let mutedUntil = 0;
  const recent = [];

  function remember(text) {
    recent.push({ t: Date.now(), text: norm(text) });
    while (recent.length > 10) recent.shift();
    mutedUntil = Math.max(mutedUntil, Date.now() + 1500 + text.split(/\s+/).length * 420);
  }

  function isEcho(text) {
    const w = norm(text).split(" "), now = Date.now();
    return w.length >= 5 && recent.some(r => now - r.t < 15000 && hasRun(w, r.text.split(" "), 5));
  }

  // ---- UI Status Box and Error Alert ----
  let pillEl = null;
  let errorEl = null;

  function ensurePill() {
    if (!pillEl) {
      pillEl = document.createElement("div");
      pillEl.id = "auraVoiceStatusBox";
      pillEl.setAttribute("role", "status");
      pillEl.style.cssText = "position:fixed;left:12px;bottom:12px;max-width:85vw;padding:10px 14px;border-radius:10px;background:#0f172a;color:#f8fafc;font:600 14px system-ui,-apple-system,sans-serif;z-index:99999;box-shadow:0 4px 12px rgba(0,0,0,0.4);border:1px solid #334155;display:flex;flex-direction:column;gap:4px;";
      document.body.appendChild(pillEl);
    }
  }

  function updatePill(state, detail) {
    ensurePill();
    const micText = wantListening ? "Listening" : "Standby";
    pillEl.innerHTML = `
      <div style="display:flex;align-items:center;gap:8px;">
        <span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${wantListening ? '#22c55e' : '#94a3b8'};"></span>
        <span style="font-weight:700;color:#38bdf8;">AURA Voice</span>
        <span style="color:#94a3b8;font-size:12px;">(Mic: ${micText})</span>
      </div>
      <div style="color:#e2e8f0;font-size:13px;">${detail || ""}</div>
    `;
  }

  function showErrorAlert(msg) {
    if (!errorEl) {
      errorEl = document.createElement("div");
      errorEl.id = "auraBackendErrorAlert";
      errorEl.setAttribute("role", "alert");
      errorEl.style.cssText = "position:fixed;left:12px;bottom:80px;max-width:85vw;padding:10px 14px;border-radius:8px;background:#7f1d1d;color:#fee2e2;font:600 13px system-ui;z-index:99999;box-shadow:0 4px 12px rgba(0,0,0,0.4);border:1px solid #ef4444;";
      document.body.appendChild(errorEl);
    }
    errorEl.textContent = "⚠ " + msg;
    errorEl.style.display = "block";
  }

  function hideErrorAlert() {
    if (errorEl) {
      errorEl.style.display = "none";
    }
  }

  async function say(text) {
    remember(text);
    updatePill("speaking", text);
    try {
      const r = await fetch(API + "/api/aura/speech/say", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text })
      });
      if (!r.ok) throw new Error("Backend say failed with status " + r.status);
      backendOK = true;
      hideErrorAlert();
    } catch (e) {
      backendOK = false;
      showErrorAlert("AURA backend speech offline. Retrying quietly...");
    }
    await sleep(mutedUntil - Date.now());
  }

  let lastAnn = 0;
  setInterval(async () => {
    try {
      const r = await fetch(API + "/api/aura/state");
      if (r.ok) {
        const s = await r.json();
        backendOK = true;
        hideErrorAlert();
        if (s.announcement_id && s.announcement_id !== lastAnn) {
          lastAnn = s.announcement_id;
          if (s.last_announcement) remember(s.last_announcement);
        }
      }
    } catch (e) {
      backendOK = false;
    }
  }, 1200);

  // ---- listening: Single recognition controller ----
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  let rec = null, handler = null, wantListening = false;

  function tryStart() {
    return new Promise(resolve => {
      if (!SR) return resolve(false);
      if (rec) {
        rec.onend = null;
        try { rec.abort(); } catch (_) { }
      }
      let started = false;
      rec = new SR();
      rec.lang = "en-IN";
      rec.continuous = true;
      rec.interimResults = true;
      rec.maxAlternatives = 3;

      rec.onstart = () => {
        started = true;
        wantListening = true;
        updatePill("listening", "Listening for speech...");
        resolve(true);
      };

      rec.onresult = e => {
        for (let i = e.resultIndex; i < e.results.length; i++) {
          const res = e.results[i];
          const alts = [];
          for (let j = 0; j < res.length; j++) {
            alts.push(res[j].transcript.trim());
          }
          const t = alts[0];
          if (!t || Date.now() < mutedUntil || isEcho(t)) continue;
          updatePill("heard", "Heard: " + t);
          if (handler) {
            handler(t, alts, res.isFinal);
          }
        }
      };

      rec.onerror = e => {
        if (e.error === "not-allowed" || e.error === "service-not-allowed") {
          wantListening = false;
          showErrorAlert("Microphone access denied. Please allow microphone in Chrome.");
        }
      };

      rec.onend = () => {
        if (wantListening) {
          setTimeout(() => {
            try { rec.start(); } catch (_) { }
          }, 300);
        }
      };

      try {
        rec.start();
      } catch (e) {
        return resolve(false);
      }
      setTimeout(() => { if (!started) resolve(false); }, 6000);
    });
  }

  function waitGesture() {
    return new Promise(resolve => {
      const evs = ["keydown", "click", "touchstart"];
      const on = e => {
        evs.forEach(n => window.removeEventListener(n, on, true));
        resolve();
      };
      evs.forEach(n => window.addEventListener(n, on, true));
    });
  }

  async function enableVoice() {
    if (!SR) {
      await say("Voice listening is not supported in this browser. Please open AURA in Chrome.");
      return false;
    }
    if (await tryStart()) return true;
    updatePill("permission", "Press any key to enable microphone");
    await say("I need permission to listen. Press any key once.");
    await waitGesture();
    const ok = await tryStart();
    if (!ok) {
      await say("I could not open the microphone. Please allow microphone access in Chrome and reload.");
    }
    return ok;
  }

  // ---- portal: index.html ----
  function ask(prompt) {
    return new Promise(async resolve => {
      let done = false;
      const finish = v => {
        if (done) return;
        done = true;
        handler = null;
        window.removeEventListener("keydown", onKey, true);
        resolve(v);
      };
      const onKey = e => {
        if (e.key === "1") { e.preventDefault(); e.stopImmediatePropagation(); finish("blind"); }
        else if (e.key === "2") { e.preventDefault(); e.stopImmediatePropagation(); finish("deaf"); }
      };
      window.addEventListener("keydown", onKey, true);
      await say(prompt);
      handler = (t, alts, isFinal) => {
        for (const a of (alts || [t])) {
          const v = classify(a);
          if (v) return finish(v);
        }
      };
      setTimeout(() => finish(null), 10000);
    });
  }

  async function portalFlow(mode) {
    const h = new Date().getHours();
    const greeting = (h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening") + ", welcome to AURA.";
    await say(greeting);
    await enableVoice();
    for (let i = 0; i < 5; i++) {
      const q = i === 0
        ? "Are you visually impaired, or deaf?"
        : "Please say visually impaired, or say deaf.";
      const ans = await ask(q);
      if (ans === "blind") {
        localStorage.setItem(MODE_KEY, "blind");
        await say("Okay. Opening voice navigation.");
        location.href = "navigation.html";
        return;
      }
      if (ans === "deaf") {
        localStorage.setItem(MODE_KEY, "normal");
        await say("Okay. Opening sign language communication.");
        location.href = "communication.html";
        return;
      }
      if (ans === "normal") {
        localStorage.setItem(MODE_KEY, "normal");
        await say("Okay. Opening the dashboard.");
        location.href = "dashboard.html";
        return;
      }
    }
    await say("Press 1 if you are visually impaired, or 2 if you are deaf.");
  }

  // ---- navigation page: navigation.html ----
  function navActive() {
    const el = document.getElementById("toggleNavText");
    return !!el && /stop/i.test(el.textContent);
  }

  function clickToggle() {
    const b = document.getElementById("toggleNavBtn");
    if (b) b.click();
  }

  function ensureCameraVisible() {
    const cameraBody = document.getElementById("cameraBody");
    if (cameraBody && !cameraBody.classList.contains("expanded")) {
      const toggleBtn = document.getElementById("toggleCameraBtn");
      if (toggleBtn) toggleBtn.click();
    }
  }

  function ensureCameraHidden() {
    const cameraBody = document.getElementById("cameraBody");
    if (cameraBody && cameraBody.classList.contains("expanded")) {
      const toggleBtn = document.getElementById("toggleCameraBtn");
      if (toggleBtn) toggleBtn.click();
    }
  }

  async function onCommand(raw, alts) {
    const list = alts && alts.length ? alts : [raw];
    let pick = null;
    for (const a of list) {
      const c = afterWake(a);
      if (c !== null) { pick = c; break; }
    }
    if (pick === null) {
      for (const a of list) {
        const c = norm(a);
        if (pageIntent(c) !== "BACKEND" || KNOWN.test(c)) { pick = c; break; }
      }
    }
    if (pick === null) return;
    if (pick === "") { await say("Yes?"); return; }

    const intent = pageIntent(pick);
    switch (intent) {
      case "MODE_RESET":
        localStorage.removeItem(MODE_KEY);
        await say("Okay. Let's choose again.");
        location.href = "index.html?reset=1";
        return;
      case "OPEN_COMM":
        await say("Opening sign language communication.");
        location.href = "communication.html";
        return;
      case "OPEN_DASH":
        await say("Opening the dashboard.");
        location.href = "dashboard.html";
        return;
      case "OPEN_HOME":
        await say("Going home.");
        location.href = "index.html";
        return;
      case "CAMERA":
        {
          const toggleBtn = document.getElementById("toggleCameraBtn");
          if (toggleBtn) toggleBtn.click();
          await say("Toggling the camera preview.");
        }
        return;
      case "START":
        if (navActive()) {
          await say("Navigation is already running.");
        } else {
          clickToggle();
        }
        ensureCameraVisible();
        return;
      case "STOP": {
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
      default:
        try {
          await fetch(API + "/api/aura/voice/command", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ transcript: pick })
          });
        } catch (e) {
          await say("I cannot reach the AURA backend.");
        }
    }
  }

  async function navFlow() {
    updatePill("starting", "Starting voice control...");
    if (!(await enableVoice())) return;
    handler = onCommand;
    await say("Voice control is on. Say start to start navigation, stop to stop, what is ahead, repeat, or help.");
  }

  // Export shared controller for test mocking and cross-script coordination
  window.__auraVoiceGateway = {
    say,
    classify,
    pageIntent,
    tryStart,
    enableVoice,
    onCommand
  };

  const params = new URLSearchParams(location.search);
  if (params.get("reset") === "1") localStorage.removeItem(MODE_KEY);
  const mode = localStorage.getItem(MODE_KEY);
  const page = location.pathname.split("/").pop() || "index.html";

  if (page === "index.html") {
    portalFlow(mode);
  } else if (page === "navigation.html") {
    navFlow();
  }
})();
