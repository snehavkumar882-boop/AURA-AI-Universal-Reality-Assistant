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
    if (/\b(visual|visually|blind|vision|yes|yeah|yep)\b/.test(t)) return "blind";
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
    for (let i = 0; i + n <= a.length; i++) if (s.includes(" " + a.slice(i, i + n).join(" ") + " ")) return true;
    return false;
  }
  function pageIntent(cmd) {
    if (/\b(change mode|reset mode|switch mode)\b/.test(cmd)) return "MODE_RESET";
    if (/\b(open|close|show|hide|turn on|turn off|toggle)\b.*\bcamera\b/.test(cmd)) return "CAMERA";
    if (/\b(open|go to|take me to|switch to)\b.*\b(sign language|communication)\b/.test(cmd)) return "OPEN_COMM";
    if (/\b(open|go to|take me to)\b.*\b(dashboard|settings)\b/.test(cmd)) return "OPEN_DASH";
    if (/\b(open|go to|take me to)\b.*\b(home|portal|main menu)\b/.test(cmd)) return "OPEN_HOME";
    if (/\b(start|begin|activate)\b/.test(cmd)) return "START";
    if (/\b(stop|halt|pause|shut|emergency)\b/.test(cmd)) return "STOP";
    return "BACKEND";
  }

  // ---- ONE VOICE: browser speech stays silent while the Mac voice (backend) works ----
  let backendOK = true;
  if (window.speechSynthesis && !window.__auraMute) {
    window.__auraMute = true;
    const orig = SpeechSynthesis.prototype.speak;
    SpeechSynthesis.prototype.speak = function (u) { if (backendOK && !u.__aura) return; return orig.call(this, u); };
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
  let pillEl = null;
  function pill(text) {
    if (!pillEl) {
      pillEl = document.createElement("div");
      pillEl.setAttribute("role", "status");
      pillEl.style.cssText = "position:fixed;left:12px;bottom:12px;max-width:80vw;padding:10px 14px;border-radius:10px;background:#111827;color:#fff;font:600 15px system-ui;z-index:99999;box-shadow:0 2px 10px #0006";
      document.body.appendChild(pillEl);
    }
    pillEl.textContent = "AURA voice: " + text;
  }
  async function say(text) {
    remember(text); pill(text);
    try {
      const r = await fetch(API + "/api/aura/speech/say", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) });
      if (!r.ok) throw new Error("say failed");
      backendOK = true;
    } catch (e) {
      backendOK = false;
      if (window.speechSynthesis) { const u = new SpeechSynthesisUtterance(text); u.__aura = true; speechSynthesis.cancel(); speechSynthesis.speak(u); }
    }
    await sleep(mutedUntil - Date.now());
  }
  let lastAnn = 0;
  setInterval(async () => {
    try {
      const s = await (await fetch(API + "/api/aura/state")).json();
      backendOK = true;
      if (s.announcement_id && s.announcement_id !== lastAnn) {
        lastAnn = s.announcement_id;
        if (s.last_announcement) remember(s.last_announcement);
      }
    } catch (e) { backendOK = false; }
  }, 1000);

  // ---- listening ----
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  let rec = null, handler = null, wantListening = false;
  function tryStart() {
    return new Promise(resolve => {
      if (!SR) return resolve(false);
      if (rec) { rec.onend = null; try { rec.abort(); } catch (_) { } }
      let started = false;
      rec = new SR();
      rec.lang = "en-IN"; rec.continuous = true; rec.interimResults = false; rec.maxAlternatives = 3;
      rec.onstart = () => { started = true; wantListening = true; pill("listening"); resolve(true); };
      rec.onresult = e => {
        for (let i = e.resultIndex; i < e.results.length; i++) {
          if (!e.results[i].isFinal) continue;
          const alts = [];
          for (let j = 0; j < e.results[i].length; j++) alts.push(e.results[i][j].transcript.trim());
          const t = alts[0];
          if (!t || Date.now() < mutedUntil || isEcho(t)) continue;
          pill("heard: " + t);
          if (handler) handler(t, alts);
        }
      };
      rec.onerror = e => { if (e.error === "not-allowed" || e.error === "service-not-allowed") wantListening = false; };
      rec.onend = () => { if (wantListening) setTimeout(() => { try { rec.start(); } catch (_) { } }, 300); };
      try { rec.start(); } catch (e) { return resolve(false); }
      setTimeout(() => { if (!started) resolve(false); }, 6000);
    });
  }
  function waitGesture() {
    return new Promise(resolve => {
      const evs = ["keydown", "click", "touchstart"];
      const on = e => { e.preventDefault(); e.stopImmediatePropagation(); evs.forEach(n => window.removeEventListener(n, on, true)); resolve(); };
      evs.forEach(n => window.addEventListener(n, on, true));
    });
  }
  async function enableVoice() {
    if (!SR) { await say("Voice listening is not supported in this browser. Please open AURA in Chrome."); return false; }
    if (await tryStart()) return true;
    await say("I need permission to listen. Press any key once.");
    await waitGesture();
    const ok = await tryStart();
    if (!ok) await say("I could not open the microphone. Please allow microphone access in Chrome and reload.");
    return ok;
  }

  // ---- portal ----
  function ask(prompt) {
    return new Promise(async resolve => {
      let done = false;
      const finish = v => { if (done) return; done = true; handler = null; window.removeEventListener("keydown", onKey, true); resolve(v); };
      const onKey = e => {
        if (e.key === "1") { e.preventDefault(); e.stopImmediatePropagation(); finish("blind"); }
        else if (e.key === "2") { e.preventDefault(); e.stopImmediatePropagation(); finish("deaf"); }
      };
      window.addEventListener("keydown", onKey, true);
      await say(prompt);
      handler = (t, alts) => { for (const a of (alts || [t])) { const v = classify(a); if (v) return finish(v); } };
      setTimeout(() => finish(null), 10000);
    });
  }
  async function portalFlow(mode) {
    // AURA_V3: always ask
    const h = new Date().getHours();
    await say((h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening") + ", welcome to AURA.");
    await enableVoice();
    for (let i = 0; i < 5; i++) {
      const ans = await ask(i === 0 ? "Are you visually impaired, or deaf? Say visually impaired, or say deaf." : "Please say visually impaired, or deaf.");
      if (ans === "blind") { localStorage.setItem(MODE_KEY, "blind"); await say("Okay. Opening voice navigation."); location.href = "navigation.html"; return; }
      if (ans === "deaf") { localStorage.setItem(MODE_KEY, "normal"); await say("Okay. Opening sign language communication."); location.href = "communication.html"; return; }
      if (ans === "normal") { localStorage.setItem(MODE_KEY, "normal"); await say("Okay. Opening the dashboard."); location.href = "dashboard.html"; return; }
    }
    await say("Press 1 if you are visually impaired, or 2 if you are deaf.");
  }

  // ---- navigation page ----
  function navActive() { const el = document.getElementById("toggleNavText"); return !!el && /stop/i.test(el.textContent); }
  function clickToggle() { const b = document.getElementById("toggleNavBtn"); if (b) b.click(); }
  async function onCommand(raw, alts) {
    const list = alts && alts.length ? alts : [raw];
    let pick = null;
    for (const a of list) { const c = afterWake(a); if (c !== null) { pick = c; break; } }
    if (pick === null) for (const a of list) { const c = norm(a); if (pageIntent(c) !== "BACKEND" || KNOWN.test(c)) { pick = c; break; } }
    if (pick === null) return;
    if (pick === "") { await say("Yes?"); return; }
    switch (pageIntent(pick)) {
      case "MODE_RESET": localStorage.removeItem(MODE_KEY); await say("Okay. Let's choose again."); location.href = "index.html?reset=1"; return;
      case "OPEN_COMM": await say("Opening sign language communication."); location.href = "communication.html"; return;
      case "OPEN_DASH": await say("Opening the dashboard."); location.href = "dashboard.html"; return;
      case "OPEN_HOME": await say("Going home."); location.href = "index.html"; return;
      case "CAMERA": {
        const k = { key: "c", code: "KeyC", keyCode: 67, which: 67, bubbles: true };
        document.dispatchEvent(new KeyboardEvent("keydown", k));
        document.dispatchEvent(new KeyboardEvent("keyup", k));
        await say("Toggling the camera preview.");
        return;
      }
      case "START": if (navActive()) await say("Navigation is already running."); else clickToggle(); return;
      case "STOP": if (navActive()) clickToggle(); else await say("Navigation is already stopped."); return;
      default:
        try { await fetch(API + "/api/aura/voice/command", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ transcript: pick }) }); }
        catch (e) { await say("I cannot reach the AURA backend."); }
    }
  }
  async function navFlow() {
    pill("starting voice control...");
    if (!(await enableVoice())) return;
    handler = onCommand;
    await say("Voice control is on. Say start to start navigation. Say stop to stop. Say open camera to open the camera. Say what is ahead, repeat, or help.");
  }

  const params = new URLSearchParams(location.search);
  if (params.get("reset") === "1") localStorage.removeItem(MODE_KEY);
  const mode = localStorage.getItem(MODE_KEY);
  const page = location.pathname.split("/").pop() || "index.html";
  if (page === "index.html") portalFlow(mode);
  else if (page === "navigation.html") navFlow();
})();
