// ============================================================
// AURA NAVIGATION (MODE A) — VOICE-FIRST CONTROLLER
// Hands-free non-visual interaction, audio tones, speech sync
// ============================================================

document.addEventListener("DOMContentLoaded", function () {
    const API_BASE = "http://127.0.0.1:5000";

    // DOM Elements
    const statusIndicator = document.getElementById("statusIndicator");
    const statusTitle = document.getElementById("statusTitle");
    const statusSubtitle = document.getElementById("statusSubtitle");
    const liveAriaRegion = document.getElementById("liveAriaRegion");

    const toggleNavBtn = document.getElementById("toggleNavBtn");
    const toggleNavText = document.getElementById("toggleNavText");
    const voiceQueryBtn = document.getElementById("voiceQueryBtn");
    const repeatBtn = document.getElementById("repeatBtn");
    const describeBtn = document.getElementById("describeBtn");

    const latestAnnouncementText = document.getElementById("latestAnnouncementText");
    const latestAnnouncementMeta = document.getElementById("latestAnnouncementMeta");
    const historyList = document.getElementById("historyList");

    const toggleCameraBtn = document.getElementById("toggleCameraBtn");
    const cameraBody = document.getElementById("cameraBody");
    const cameraFeed = document.getElementById("cameraFeed");
    const cameraToggleIcon = document.getElementById("cameraToggleIcon");

    let isNavActive = false;
    let pollInterval = null;
    let lastSeenAnnouncementId = 0;
    let audioCtx = null;

    // Retrieve authentication token
    const token = sessionStorage.getItem("aura_token") || "";

    function getAuthHeaders() {
        const headers = { "Content-Type": "application/json" };
        if (token) {
            headers["Authorization"] = `Bearer ${token}`;
        }
        return headers;
    }

    // ========================================================
    // ACCESSIBILITY SOUND SYNTHESIZER (WEB AUDIO API)
    // ========================================================
    function initAudioContext() {
        if (!audioCtx) {
            const AudioContext = window.AudioContext || window.webkitAudioContext;
            if (AudioContext) {
                audioCtx = new AudioContext();
            }
        }
    }

    function playAudioCue(type) {
        try {
            initAudioContext();
            if (!audioCtx) return;

            const now = audioCtx.currentTime;
            const osc = audioCtx.createOscillator();
            const gain = audioCtx.createGain();
            osc.connect(gain);
            gain.connect(audioCtx.destination);

            if (type === "DANGER") {
                // High alert double-beep (880Hz)
                osc.type = "sawtooth";
                osc.frequency.setValueAtTime(880, now);
                gain.gain.setValueAtTime(0.3, now);
                gain.gain.exponentialRampToValueAtTime(0.01, now + 0.25);
                osc.start(now);
                osc.stop(now + 0.25);
            } else if (type === "CAUTION") {
                // Warning chime (440Hz)
                osc.type = "triangle";
                osc.frequency.setValueAtTime(440, now);
                gain.gain.setValueAtTime(0.25, now);
                gain.gain.exponentialRampToValueAtTime(0.01, now + 0.3);
                osc.start(now);
                osc.stop(now + 0.3);
            } else if (type === "READY") {
                // Rising pleasant chime
                osc.type = "sine";
                osc.frequency.setValueAtTime(440, now);
                osc.frequency.exponentialRampToValueAtTime(880, now + 0.2);
                gain.gain.setValueAtTime(0.2, now);
                gain.gain.exponentialRampToValueAtTime(0.01, now + 0.3);
                osc.start(now);
                osc.stop(now + 0.3);
            }
        } catch (e) {
            console.warn("Audio cue error:", e);
        }
    }

    // Backend already speaks these messages. Keep browser silent.
    function announceOnly(text) {
        if (!text) return;
        if (liveAriaRegion) liveAriaRegion.textContent = text;
    }

    // Spoken feedback through browser Web Speech API as instant local fallback
    function speakLocally(text) {
        if (!text) return;
        // Screen reader announcement
        if (liveAriaRegion) {
            liveAriaRegion.textContent = text;
        }
        if ("speechSynthesis" in window) {
            window.speechSynthesis.cancel();
            const utterance = new SpeechSynthesisUtterance(text);
            utterance.rate = 1.1;
            window.speechSynthesis.speak(utterance);
        }
    }

    // ========================================================
    // NAVIGATION LIFECYCLE
    // ========================================================
    async function startNavigation() {
        announceOnly("Starting AURA navigation. Vision engine is activating.");
        updateUIStatus("starting", "Activating Vision Pipeline...", "Connecting camera and depth models");

        try {
            const res = await fetch(`${API_BASE}/api/aura/navigation/start`, {
                method: "POST",
                headers: getAuthHeaders(),
                body: JSON.stringify({})
            });
            const data = await res.json();

            if (res.ok && data.success) {
                isNavActive = true;
                updateUINavActive(true);
                playAudioCue("READY");
                startStatePolling();
                if (cameraBody.classList.contains("expanded")) {
                    attachCameraStream();
                }
            } else {
                updateUIStatus("error", "Failed to start", data.message || "Camera unavailable");
                speakLocally(`Navigation start failed: ${data.message || "Please check camera permissions."}`);
            }
        } catch (err) {
            console.error("Navigation start error:", err);
            updateUIStatus("error", "Connection Error", "Could not reach backend");
            speakLocally("Error connecting to AURA backend.");
        }
    }

    async function stopNavigation() {
        announceOnly("Stopping AURA navigation. System in standby.");
        updateUIStatus("starting", "Pausing navigation...", "Releasing speech channels");

        try {
            const res = await fetch(`${API_BASE}/api/aura/navigation/stop`, {
                method: "POST",
                headers: getAuthHeaders(),
                body: JSON.stringify({})
            });
            const data = await res.json();

            isNavActive = false;
            updateUINavActive(false);
            updateUIStatus("offline", "Navigation Paused", "System in standby");
            if (cameraFeed) cameraFeed.src = "";
        } catch (err) {
            console.error("Navigation stop error:", err);
            isNavActive = false;
            updateUINavActive(false);
            updateUIStatus("offline", "Navigation Stopped", "Standby");
        }
    }

    function toggleNavigation() {
        initAudioContext();
        if (isNavActive) {
            stopNavigation();
        } else {
            startNavigation();
        }
    }

    // ========================================================
    // VOICE QUERY / ASSISTANT
    // ========================================================
    function handleVoiceQuery() {
        initAudioContext();
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

        if (SpeechRecognition) {
            speakLocally("Listening for your command.");
            const recognizer = new SpeechRecognition();
            recognizer.lang = "en-US";
            recognizer.interimResults = false;
            recognizer.maxAlternatives = 1;

            recognizer.onstart = function () {
                voiceQueryBtn.style.borderColor = "var(--color-accent)";
            };

            recognizer.onresult = async function (event) {
                const transcript = event.results[0][0].transcript;
                console.log("Recognized query:", transcript);
                voiceQueryBtn.style.borderColor = "";
                await sendVoiceCommand(transcript);
            };

            recognizer.onerror = function (e) {
                console.warn("Speech recognition error:", e);
                voiceQueryBtn.style.borderColor = "";
                speakLocally("Speech recognition could not hear you. Please try again.");
            };

            recognizer.start();
        } else {
            // Text prompt fallback for testing without WebSpeech mic permissions
            const text = prompt("AURA Voice Command (e.g. 'what is ahead', 'status', 'surroundings'):");
            if (text) {
                sendVoiceCommand(text);
            }
        }
    }

    async function sendVoiceCommand(transcript) {
        announceOnly(`Processing query: ${transcript}`);
        try {
            const res = await fetch(`${API_BASE}/api/aura/voice/command`, {
                method: "POST",
                headers: getAuthHeaders(),
                body: JSON.stringify({ transcript: transcript })
            });
            const data = await res.json();
            if (res.ok && data.success) {
                const reply = data.response || "No description available.";
                announceOnly(reply);
                setLatestAnnouncement(reply, "INFO");
            } else {
                speakLocally("Could not process voice command.");
            }
        } catch (e) {
            speakLocally("Error sending voice command.");
        }
    }

    async function repeatLastAnnouncement() {
        initAudioContext();
        try {
            const res = await fetch(`${API_BASE}/api/aura/announcements/repeat`, {
                method: "POST",
                headers: getAuthHeaders(),
                body: JSON.stringify({})
            });
            const data = await res.json();
            if (data.repeated) {
                announceOnly(data.repeated);
            } else {
                speakLocally("No previous announcement to repeat.");
            }
        } catch (e) {
            speakLocally("Could not repeat announcement.");
        }
    }

    async function describeSurroundings() {
        await sendVoiceCommand("what is around me");
    }

    // ========================================================
    // REAL-TIME STATE TELEMETRY POLLING
    // ========================================================
    function startStatePolling() {
        if (pollInterval) clearInterval(pollInterval);
        pollInterval = setInterval(fetchState, 1500);
        fetchState();
    }

    async function fetchState() {
        try {
            const res = await fetch(`${API_BASE}/api/aura/state`, {
                headers: getAuthHeaders()
            });
            if (!res.ok) return;
            const state = await res.json();

            // Status indicator
            if (state.status === "ONLINE") {
                updateUIStatus("online", "Vision Pipeline Active", `Tracking ${state.object_count || 0} objects · Safety: ${state.overall_safety || "NORMAL"}`);
            } else if (state.status === "ERROR") {
                updateUIStatus("error", "Hardware / Permission Error", state.error || "Camera error");
            }

            // Sync announcement
            if (state.last_announcement && state.announcement_id !== lastSeenAnnouncementId) {
                lastSeenAnnouncementId = state.announcement_id;
                setLatestAnnouncement(state.last_announcement, state.overall_safety === "DANGER" ? "DANGER" : "INFO");
                if (state.overall_safety === "DANGER") {
                    playAudioCue("DANGER");
                }
            }

            // Sync history list
            if (state.announcements && Array.isArray(state.announcements)) {
                renderHistory(state.announcements);
            }
        } catch (e) {
            // Silently swallow intermittent network hiccups
        }
    }

    function setLatestAnnouncement(text, priority) {
        if (!latestAnnouncementText) return;
        latestAnnouncementText.textContent = text;
        const now = new Date().toLocaleTimeString();
        latestAnnouncementMeta.textContent = `Announced at ${now} · Priority: ${priority}`;

        if (priority === "DANGER") {
            latestAnnouncementText.style.color = "var(--color-danger)";
        } else if (priority === "CAUTION") {
            latestAnnouncementText.style.color = "var(--color-caution)";
        } else {
            latestAnnouncementText.style.color = "#ffffff";
        }
    }

    function renderHistory(items) {
        if (!historyList) return;
        historyList.innerHTML = "";
        const reversed = items.slice(-10).reverse();

        reversed.forEach(item => {
            const li = document.createElement("li");
            const prio = (item.priority || "INFO").toLowerCase();
            li.className = `history-item ${prio}`;

            const badgeClass = prio === "danger" ? "badge-danger" : (prio === "caution" ? "badge-caution" : "badge-info");

            li.innerHTML = `
                <span>${item.text}</span>
                <span class="badge ${badgeClass}">${item.priority || "INFO"}</span>
            `;
            historyList.appendChild(li);
        });
    }

    // ========================================================
    // UI UPDATES
    // ========================================================
    function updateUIStatus(status, title, subtitle) {
        if (statusIndicator) {
            statusIndicator.className = `status-indicator ${status}`;
        }
        if (statusTitle) statusTitle.textContent = title;
        if (statusSubtitle) statusSubtitle.textContent = subtitle;
    }

    function updateUINavActive(active) {
        if (toggleNavBtn) {
            if (active) {
                toggleNavBtn.classList.add("active");
                toggleNavText.textContent = "Stop Navigation (Space)";
                toggleNavBtn.setAttribute("aria-label", "Stop Navigation. Spacebar shortcut.");
            } else {
                toggleNavBtn.classList.remove("active");
                toggleNavText.textContent = "Start Navigation (Space)";
                toggleNavBtn.setAttribute("aria-label", "Start Navigation. Spacebar shortcut.");
            }
        }
    }

    function attachCameraStream() {
        if (cameraFeed) {
            const streamUrl = `${API_BASE}/api/aura/video_feed${token ? `?token=${encodeURIComponent(token)}` : ''}`;
            cameraFeed.src = streamUrl;
        }
    }

    // ========================================================
    // KEYBOARD SHORTCUTS
    // ========================================================
    document.addEventListener("keydown", function (e) {
        // Prevent triggering when inside an input field
        if (["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) {
            return;
        }

        const key = e.key.toLowerCase();

        if (e.code === "Space") {
            e.preventDefault();
            toggleNavigation();
        } else if (key === "m") {
            e.preventDefault();
            handleVoiceQuery();
        } else if (key === "r") {
            e.preventDefault();
            repeatLastAnnouncement();
        } else if (key === "s") {
            e.preventDefault();
            describeSurroundings();
        } else if (key === "c") {
            e.preventDefault();
            toggleCameraSection();
        } else if (key === "h") {
            e.preventDefault();
            speakHelp();
        } else if (key === "1") {
            window.location.href = "index.html";
        } else if (key === "2") {
            window.location.href = "communication.html";
        }
    });

    function toggleCameraSection() {
        const isExpanded = cameraBody.classList.toggle("expanded");
        cameraToggleIcon.textContent = isExpanded ? "▲" : "▼";
        toggleCameraBtn.setAttribute("aria-expanded", isExpanded ? "true" : "false");
        if (isExpanded) {
            attachCameraStream();
            speakLocally("Camera preview expanded.");
        } else {
            if (cameraFeed) cameraFeed.src = "";
            speakLocally("Camera preview collapsed.");
        }
    }

    function speakHelp() {
        const helpText = "AURA Keyboard Shortcuts: Press Space to start or stop navigation. Press M to ask AURA a question. Press R to repeat the last announcement. Press S to describe your surroundings. Press C to toggle camera preview. Press 1 for Mode Chooser, or Press 2 for Sign Language Communication.";
        speakLocally(helpText);
    }

    // Event Listeners
    // AURA_TAP_TO_START: tap anywhere outside controls to start only.
    document.addEventListener("click", function (e) {
        if (isNavActive) return;
        if (e.target.closest("button, a, input, textarea, select, kbd, footer")) return;
        toggleNavigation();
    });

    toggleNavBtn.addEventListener("click", toggleNavigation);
    voiceQueryBtn.addEventListener("click", handleVoiceQuery);
    repeatBtn.addEventListener("click", repeatLastAnnouncement);
    describeBtn.addEventListener("click", describeSurroundings);
    toggleCameraBtn.addEventListener("click", toggleCameraSection);

    // Initial greeting
    setTimeout(() => {
        speakLocally("AURA ready. Tap anywhere or press Space to start. Press H for help.");
        startStatePolling();
    }, 400);
});
