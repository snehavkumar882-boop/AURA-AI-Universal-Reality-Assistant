(function () {
  "use strict";
  const API = "http://127.0.0.1:5000";
  const MODE_KEY = "aura_user_mode";
  const norm = s => String(s || "").toLowerCase().replace(/[^a-z0-9' ]/g, " ").replace(/\s+/g, " ").trim();
  function classify(text) {
    const t = norm(text);
    if (/(can'?t|cannot|unable to|don'?t) see/.test(t)) return "blind";
    if (/\bnot\b/.test(t)) return "normal";
    if (/\b(visual|visually|blind|vision)\b/.test(t)) return "blind";
    if (/\b(no|nope|normal|deaf|hearing|mute|dumb|speech|speak|speaking|fine|sighted)\b/.test(t)) return "normal";
    if (/\b(yes|yeah|yep|yup)\b/.test(t)) return "blind";
    return null;
  }
  const WAKE = /\b(?:hey |ok |okay |hi )?(?:aura|aurora|arora|ora|ara)\b/;
  function afterWake(text) {
    const t = norm(text), m = WAKE.exec(t);
    return m ? t.slice(m.index + m[0].length).trim() : null;
  }
  function hasRun(a, b, n) {
    const s = " " + b.join(" ") + " ";
    if (a.length < n) return a.length > 0 && s.includes(" " + a.join(" ") + " ");
    for (let i = 0; i + n <= a.length; i++) {
      if (s.includes(" " + a.slice(i, i + n).join(" ") + " ")) return true;
    }
    return false;
  }
  function pageIntent(cmd) {
    if (/\b(change mode|reset mode|switch mode)\b/.test(cmd)) return "MODE_RESET";
    if (/\b(not visually impaired|normal mode|manual mode)\b/.test(cmd)) return "MODE_NORMAL";
    if (/\b(open|go to|take me to|switch to)\b.*\b(sign language|communication)\b/.test(cmd)) return "OPEN_COMM";
    if (/\b(open|go to|take me to)\b.*\b(dashboard|settings)\b/.test(cmd)) return "OPEN_DASH";
    if (/\b(open|go to|take me to)\b.*\b(home|portal|main menu)\b/.test(cmd)) return "OPEN_HOME";
    if (/\b(start|begin|activate)\b/.test(cmd)) return "START";
    if (/\b(stop|halt|pause|shut|emergency)\b/.test(cmd)) return "STOP";
    return "BACKEND";
  }
  if (typeof module !== "undefined") { module.exports = { norm, classify, afterWake, hasRun, pageIntent }; return; }

  const sleep = ms => new Promise(r => setTimeout(r, Math.max(0, ms)));
  let mutedUntil = 0;
  const recent = [];
  function remember(text) {
    recent.push({ t: Date.now(), text: norm(text) });
    while (recent.length > 10) recent.shift();
    mutedUntil = Math.max(mutedUntil, Date.now() + 900 + text.split(/\s+/).length * 420);
  }
  function isEcho(text) {
    const w = norm(text).split(" "), now = Date.now();
    return recent.some(r => now - r.t < 15000 && hasRun(w, r.text.split(" "), 3));
  }
  async function say(text) {
    remember(text);
    pill(text);
    try {
      const r = await fetch(API + "/api/aura/speech/say", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text })
      });
      if (!r.ok) throw new Error("say failed");
    } catch (e) {
      if ("speechSynthesis" in window) {
        speechSynthesis.cancel();
        speechSynthesis.speak(new SpeechSynthesisUtterance(text));
      }
    }
    await sleep(mutedUntil - Date.now());
  }
  let lastAnn = 0;
  setInterval(async () => {
    try {
      const s = await (await fetch(API + "/api/aura/state")).json();
      if (s.announcement_id && s.announcement_id !== lastAnn) {
        lastAnn = s.announcement_id;
        if (s.last_announcement) remember(s.last_announcement);
      }
    } catch (e) { }
  }, 1000);

  let pillEl = null;
  function pill(text) {
    if (!pillEl) {
      pillEl = document.createElement("div");
      pillEl.setAttribute("role", "status");
      pillEl.style.cssText = "position:fixed;left:12px;bottom:12px;max-width:80vw;padding:10px 14px;border-radius:10px;" +
        "background:#111827;color:#fff;font:600 15px system-ui;z-index:99999;box-shadow:0 2px 10px #0006";
      document.body.appendChild(pillEl);
    }
    pillEl.textContent = "AURA voice: " + text;
  }

  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  let rec = null, handler = null, wantListening = false;
  function tryStart() {
    return new Promise(resolve => {
      if (!SR) return resolve(false);
      let started = false;
      rec = new SR();
      rec.lang = "en-IN"; rec.continuous = true; rec.interimResults = false;
      rec.onstart = () => { started = true; wantListening = true; pill("listening. Say Hey Aura, then a command."); resolve(true); };
      rec.onresult = e => {
        for (let i = e.resultIndex; i < e.results.length; i++) {
          if (!e.results[i].isFinal) continue;
          const t = e.results[i][0].transcript.trim();
          if (!t || Date.now() < mutedUntil || isEcho(t)) continue;
          if (handler) handler(t);
        }
      };
      rec.onerror = e => { if (e.error === "not-allowed" || e.error === "service-not-allowed") wantListening = false; };
      rec.onend = () => { if (wantListening) setTimeout(() => { try { rec.start(); } catch (_) { } }, 300); };
      try { rec.start(); } catch (e) { return resolve(false); }
      setTimeout(() => { if (!started) resolve(false); }, 2500);
    });
  }
  function waitGesture() {
    return new Promise(resolve => {
      const evs = ["keydown", "click", "touchstart"];
      const on = e => {
        e.preventDefault(); e.stopImmediatePropagation();
        evs.forEach(n => window.removeEventListener(n, on, true));
        resolve();
      };
      evs.forEach(n => window.addEventListener(n, on, true));
    });
  }
  async function enableVoice() {
    if (!SR) { await say("Voice listening is not supported in this browser. Please open AURA in Chrome."); return false; }
    if (await tryStart()) return true;
    await say("Press the space bar once to turn on voice control.");
    await waitGesture();
    const ok = await tryStart();
    if (!ok) await say("I could not open the microphone. Please allow microphone access and reload.");
    return ok;
  }

  function ask(prompt) {
    return new Promise(async resolve => {
      let done = false;
      const finish = v => { if (done) return; done = true; handler = null; window.removeEventListener("keydown", onKey, true); resolve(v); };
      const onKey = e => {
        if (e.key === "1") { e.preventDefault(); e.stopImmediatePropagation(); finish("blind"); }
        else if (e.key === "2") { e.preventDefault(); e.stopImmediatePropagation(); finish("normal"); }
      };
      window.addEventListener("keydown", onKey, true);
      await say(prompt);
      handler = t => { const v = classify(t); if (v) finish(v); };
      setTimeout(() => finish(null), 10000);
    });
  }
  async function portalFlow(mode) {
    if (mode === "blind") {
      await say("Welcome back. Opening voice navigation.");
      location.href = "navigation.html";
      return;
    }
    pill("starting. Press the space bar once.");
    say("Welcome to AURA. Press the space bar once to begin.");
    await waitGesture();
    await enableVoice();
    for (let i = 0; i < 5; i++) {
      const ans = await ask("Are you visually impaired? Say yes, or say no. You can also press 1 for yes, or 2 for no.");
      if (ans === "blind") {
        localStorage.setItem(MODE_KEY, "blind");
        await say("Okay. Opening voice navigation. When it opens, press the space bar once, then just talk to me. Say Hey Aura.");
        location.href = "navigation.html";
        return;
      }
      if (ans === "normal") {
        localStorage.setItem(MODE_KEY, "normal");
        await say("Okay. Opening the dashboard.");
        location.href = "dashboard.html";
        return;
      }
      await say("Sorry, I did not catch that.");
    }
    await say("Press 1 if you are visually impaired, or 2 if you are not.");
  }

  let followUntil = 0;
  function navActive() {
    const el = document.getElementById("toggleNavText");
    return !!el && /stop/i.test(el.textContent);
  }
  function clickToggle() { const b = document.getElementById("toggleNavBtn"); if (b) b.click(); }
  async function onCommand(raw) {
    let cmd = afterWake(raw);
    if (cmd === null) {
      if (Date.now() > followUntil) return;
      cmd = norm(raw);
    }
    if (cmd === "") { followUntil = Date.now() + 7000; await say("Yes?"); return; }
    followUntil = 0;
    switch (pageIntent(cmd)) {
      case "MODE_RESET": localStorage.removeItem(MODE_KEY); await say("Okay. Let's choose again."); location.href = "index.html?reset=1"; return;
      case "MODE_NORMAL": localStorage.setItem(MODE_KEY, "normal"); await say("Okay. Opening the dashboard."); location.href = "dashboard.html"; return;
      case "OPEN_COMM": await say("Opening sign language communication."); location.href = "communication.html"; return;
      case "OPEN_DASH": await say("Opening the dashboard."); location.href = "dashboard.html"; return;
      case "OPEN_HOME": await say("Going home."); location.href = "index.html"; return;
      case "START": if (navActive()) await say("Navigation is already running."); else clickToggle(); return;
      case "STOP": if (navActive()) clickToggle(); else await say("Navigation is already stopped."); return;
      default:
        try {
          await fetch(API + "/api/aura/voice/command", {
            method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ transcript: cmd })
          });
        } catch (e) { await say("I cannot reach the AURA backend."); }
    }
  }
  async function navFlow() {
    pill("starting voice control...");
    if (!(await enableVoice())) return;
    handler = onCommand;
    await say("Voice control is on. Say Hey Aura, then start, stop, what is ahead, repeat, or help.");
    if (!navActive()) clickToggle();
  }

  const params = new URLSearchParams(location.search);
  if (params.get("reset") === "1") localStorage.removeItem(MODE_KEY);
  const mode = localStorage.getItem(MODE_KEY);
  const page = location.pathname.split("/").pop() || "index.html";
  if (page === "index.html" && mode !== "normal") portalFlow(mode);
  else if (page === "navigation.html" && mode === "blind") navFlow();
})();
