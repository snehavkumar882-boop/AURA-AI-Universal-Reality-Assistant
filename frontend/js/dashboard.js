// ============================================================
// AURA DASHBOARD — MASTER ACCESSIBLE & VOICE-FIRST CONTROLLER
// ============================================================

document.addEventListener("DOMContentLoaded", function () {

    // --------------------------------------------------------
    // 1. AUTHENTICATION & SESSION MANAGEMENT
    // --------------------------------------------------------

    const userName = sessionStorage.getItem("aura_user_full_name");
    const username = sessionStorage.getItem("aura_user_username");
    const profilePicture = sessionStorage.getItem("aura_user_profile_picture");
    const token = sessionStorage.getItem("aura_token") || "";

    if (!userName && !username) {
        window.location.href = "./index.html";
        return;
    }

    const userNameElement = document.getElementById("userName");
    const welcomeNameElement = document.getElementById("welcomeName");
    const usernameElement = document.getElementById("userUsername");

    if (userNameElement) userNameElement.textContent = userName || "User";
    if (welcomeNameElement) {
        const firstName = (userName || "User").split(" ")[0];
        welcomeNameElement.textContent = firstName;
    }
    if (usernameElement) usernameElement.textContent = username ? "@" + username : "User";

    const profileElement = document.getElementById("profilePicture");
    if (profileElement && profilePicture) {
        profileElement.style.backgroundImage = `url("${profilePicture}")`;
        profileElement.style.backgroundSize = "cover";
        profileElement.style.backgroundPosition = "center";
        profileElement.style.fontSize = "0";
    } else if (profileElement) {
        const name = userName || "User";
        const words = name.trim().split(" ");
        let initials = (words.length >= 2) ? (words[0].charAt(0) + words[words.length - 1].charAt(0)) : name.substring(0, 2);
        profileElement.textContent = initials.toUpperCase();
    }

    const dateElement = document.getElementById("currentDate");
    if (dateElement) {
        const today = new Date();
        dateElement.textContent = today.toLocaleDateString("en-IN", {
            day: "numeric", month: "long", year: "numeric"
        });
    }

    const logoutButton = document.getElementById("logoutButton");
    if (logoutButton) {
        logoutButton.addEventListener("click", function () {
            sessionStorage.clear();
            window.location.href = "./index.html";
        });
    }

    // --------------------------------------------------------
    // 2. API CONFIGURATION & AUTH HEADERS
    // --------------------------------------------------------

    const API_BASE = "http://127.0.0.1:5000";

    function authHeaders() {
        const headers = { "Content-Type": "application/json" };
        if (token) headers["Authorization"] = `Bearer ${token}`;
        return headers;
    }

    // --------------------------------------------------------
    // 3. VOICE SYNTHESIS & AUDIO ANNOUNCEMENT ENGINE (CLIENT)
    // --------------------------------------------------------

    let audioMuted = false;
    let lastSpokenAnnouncementId = 0;
    let lastSpokenText = "";

    let userSettings = {
        voice_enabled: true,
        voice_rate: 185,
        speech_volume: 1.0,
        announcement_frequency: 10.0,
        danger_distance: 0.90,
        caution_distance: 1.80,
        sign_language_enabled: true,
        voice_commands_enabled: true,
        high_contrast: false,
        large_text: false,
        reduced_motion: false
    };

    function speakText(text, priority = "INFO") {
        if (!text || audioMuted || !userSettings.voice_enabled) return;

        if ("speechSynthesis" in window) {
            // Urgent danger interrupts ongoing speech
            if (priority === "DANGER") {
                window.speechSynthesis.cancel();
            }

            const utterance = new SpeechSynthesisUtterance(text);
            // Map wpm (120-250) to speech rate (0.7 - 1.5)
            const rateMultiplier = Math.max(0.6, Math.min(2.0, userSettings.voice_rate / 185));
            utterance.rate = rateMultiplier;
            utterance.volume = Math.max(0.1, Math.min(1.0, userSettings.speech_volume));
            utterance.pitch = (priority === "DANGER") ? 1.25 : 1.0;

            window.speechSynthesis.speak(utterance);
        }
    }

    // --------------------------------------------------------
    // 4. SPOKEN ANNOUNCEMENT BANNER CONTROLS
    // --------------------------------------------------------

    const announcementBanner = document.getElementById("announcementBanner");
    const announcementPriorityBadge = document.getElementById("announcementPriorityBadge");
    const announcementTimestamp = document.getElementById("announcementTimestamp");
    const announcementLiveText = document.getElementById("announcementLiveText");
    const bannerRepeatBtn = document.getElementById("bannerRepeatBtn");
    const bannerAudioToggleBtn = document.getElementById("bannerAudioToggleBtn");
    const bannerAudioIcon = document.getElementById("bannerAudioIcon");
    const bannerAudioLabel = document.getElementById("bannerAudioLabel");

    function updateAnnouncementBanner(text, priority = "INFO", timestamp = null) {
        if (!announcementLiveText || !text) return;

        announcementLiveText.textContent = text;
        lastSpokenText = text;

        if (announcementTimestamp) {
            const timeStr = timestamp ? new Date(timestamp * 1000).toLocaleTimeString() : new Date().toLocaleTimeString();
            announcementTimestamp.textContent = timeStr;
        }

        const pri = String(priority).toUpperCase();
        if (announcementPriorityBadge) {
            announcementPriorityBadge.textContent = pri;
            announcementPriorityBadge.className = "announcement-badge";
            if (pri === "DANGER") announcementPriorityBadge.classList.add("danger");
            else if (pri === "CAUTION") announcementPriorityBadge.classList.add("caution");
            else announcementPriorityBadge.classList.add("info");
        }

        if (announcementBanner) {
            announcementBanner.classList.remove("danger", "caution");
            if (pri === "DANGER") announcementBanner.classList.add("danger");
            else if (pri === "CAUTION") announcementBanner.classList.add("caution");
        }
    }

    if (bannerAudioToggleBtn) {
        bannerAudioToggleBtn.addEventListener("click", function () {
            audioMuted = !audioMuted;
            if (bannerAudioIcon) bannerAudioIcon.textContent = audioMuted ? "🔇" : "🔊";
            if (bannerAudioLabel) bannerAudioLabel.textContent = audioMuted ? "Unmute" : "Mute";
            if (audioMuted && "speechSynthesis" in window) {
                window.speechSynthesis.cancel();
            }
        });
    }

    if (bannerRepeatBtn) {
        bannerRepeatBtn.addEventListener("click", repeatLastAnnouncement);
    }

    // --------------------------------------------------------
    // 5. NAVIGATION CONTROLS & CAMERA STREAMING
    // --------------------------------------------------------

    const startNavigationBtn = document.getElementById("startNavigationBtn");
    const stopNavigationBtn = document.getElementById("stopNavigationBtn");
    const repeatAnnouncementBtn = document.getElementById("repeatAnnouncementBtn");
    const describeSurroundingsBtn = document.getElementById("describeSurroundingsBtn");

    const startCameraButton = document.getElementById("startCameraButton");
    const startCameraButtonHero = document.getElementById("startCameraButtonHero");
    const stopCameraButton = document.getElementById("stopCameraButton");
    const cameraFeed = document.getElementById("cameraFeed");
    const cameraPlaceholder = document.getElementById("cameraPlaceholder");
    const cameraStatusDot = document.getElementById("cameraStatusDot");
    const cameraStatusText = document.getElementById("cameraStatusText");

    function setNavigationActiveUI(isActive) {
        if (isActive) {
            if (startNavigationBtn) startNavigationBtn.style.display = "none";
            if (stopNavigationBtn) stopNavigationBtn.style.display = "flex";
            if (startCameraButton) startCameraButton.style.display = "none";
            if (stopCameraButton) stopCameraButton.style.display = "inline-block";

            if (cameraFeed) {
                cameraFeed.src = `${API_BASE}/api/aura/video_feed?t=${Date.now()}`;
                cameraFeed.style.display = "block";
            }
            if (cameraPlaceholder) cameraPlaceholder.style.display = "none";
            if (cameraStatusDot) cameraStatusDot.style.background = "#34C759";
            if (cameraStatusText) cameraStatusText.textContent = "Navigation Active (Streaming)";
        } else {
            if (startNavigationBtn) startNavigationBtn.style.display = "flex";
            if (stopNavigationBtn) stopNavigationBtn.style.display = "none";
            if (startCameraButton) startCameraButton.style.display = "inline-block";
            if (stopCameraButton) stopCameraButton.style.display = "none";

            if (cameraFeed) {
                cameraFeed.src = "";
                cameraFeed.style.display = "none";
            }
            if (cameraPlaceholder) cameraPlaceholder.style.display = "block";
            if (cameraStatusDot) cameraStatusDot.style.background = "#8E8E93";
            if (cameraStatusText) cameraStatusText.textContent = "Camera Standby";
        }
    }

    function startNavigation() {
        if (cameraStatusText) cameraStatusText.textContent = "Starting Voice Navigation...";
        updateAnnouncementBanner("Starting AURA navigation. Vision engine is active.", "INFO");
        speakText("Starting AURA navigation. Vision engine is active.", "INFO");

        fetch(`${API_BASE}/api/aura/navigation/start`, {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({})
        })
        .then(r => r.json())
        .then(data => {
            if (data.success || data.status === "ONLINE") {
                setNavigationActiveUI(true);
            } else {
                setNavigationActiveUI(false);
                const msg = `Could not start navigation: ${data.message || data.error || "Camera error"}`;
                updateAnnouncementBanner(msg, "DANGER");
                speakText(msg, "DANGER");
            }
        })
        .catch(err => {
            setNavigationActiveUI(false);
            const msg = "Could not reach AURA backend. Please ensure the server is running on port 5000.";
            updateAnnouncementBanner(msg, "DANGER");
            speakText(msg, "DANGER");
        });
    }

    function stopNavigation() {
        if (cameraStatusText) cameraStatusText.textContent = "Stopping Navigation...";
        const msg = "Stopping AURA navigation. System in standby.";
        updateAnnouncementBanner(msg, "INFO");
        speakText(msg, "INFO");

        fetch(`${API_BASE}/api/aura/navigation/stop`, {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({})
        })
        .then(r => r.json())
        .then(() => {
            setNavigationActiveUI(false);
        })
        .catch(() => {
            setNavigationActiveUI(false);
        });
    }

    function repeatLastAnnouncement() {
        fetch(`${API_BASE}/api/aura/announcements/repeat`, {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({})
        })
        .then(r => r.json())
        .then(data => {
            const repeated = data.repeated || lastSpokenText || "No previous announcement to repeat.";
            updateAnnouncementBanner(repeated, "INFO");
            speakText(repeated, "INFO");
        })
        .catch(() => {
            if (lastSpokenText) speakText(lastSpokenText, "INFO");
        });
    }

    function describeSurroundings() {
        sendVoiceCommand("describe surroundings");
    }

    if (startNavigationBtn) startNavigationBtn.addEventListener("click", startNavigation);
    if (stopNavigationBtn) stopNavigationBtn.addEventListener("click", stopNavigation);
    if (repeatAnnouncementBtn) repeatAnnouncementBtn.addEventListener("click", repeatLastAnnouncement);
    if (describeSurroundingsBtn) describeSurroundingsBtn.addEventListener("click", describeSurroundings);

    if (startCameraButton) startCameraButton.addEventListener("click", startNavigation);
    if (startCameraButtonHero) startCameraButtonHero.addEventListener("click", startNavigation);
    if (stopCameraButton) stopCameraButton.addEventListener("click", stopNavigation);

    // --------------------------------------------------------
    // 6. WEB SPEECH API (VOICE COMMAND LISTENING)
    // --------------------------------------------------------

    const voiceListenBtn = document.getElementById("voiceListenBtn");
    const voiceListeningPulse = document.getElementById("voiceListeningPulse");
    const voiceStatusLabel = document.getElementById("voiceStatusLabel");
    const micIcon = document.getElementById("micIcon");
    const micBtnTitle = document.getElementById("micBtnTitle");
    const micBtnSub = document.getElementById("micBtnSub");
    const speechTranscriptRow = document.getElementById("speechTranscriptRow");
    const speechTranscriptText = document.getElementById("speechTranscriptText");

    let recognition = null;
    let isListening = false;

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

    if (SpeechRecognition) {
        recognition = new SpeechRecognition();
        recognition.continuous = false;
        recognition.interimResults = false;
        recognition.lang = "en-US";

        recognition.onstart = function () {
            isListening = true;
            if (voiceListenBtn) voiceListenBtn.classList.add("listening");
            if (voiceListeningPulse) voiceListeningPulse.classList.add("active");
            if (voiceStatusLabel) voiceStatusLabel.textContent = "Listening...";
            if (micBtnTitle) micBtnTitle.textContent = "Listening...";
            if (micBtnSub) micBtnSub.textContent = "Say a command aloud...";
            if (speechTranscriptRow) speechTranscriptRow.style.display = "flex";
            if (speechTranscriptText) speechTranscriptText.textContent = "Listening for command...";
        };

        recognition.onresult = function (event) {
            const transcript = event.results[0][0].transcript;
            if (speechTranscriptText) speechTranscriptText.textContent = `"${transcript}"`;
            sendVoiceCommand(transcript);
        };

        recognition.onerror = function (event) {
            isListening = false;
            resetMicUI();
            if (event.error !== "no-speech") {
                if (speechTranscriptText) speechTranscriptText.textContent = `Error: ${event.error}`;
            }
        };

        recognition.onend = function () {
            isListening = false;
            resetMicUI();
        };
    }

    function resetMicUI() {
        if (voiceListenBtn) voiceListenBtn.classList.remove("listening");
        if (voiceListeningPulse) voiceListeningPulse.classList.remove("active");
        if (voiceStatusLabel) voiceStatusLabel.textContent = "Mic Standby";
        if (micBtnTitle) micBtnTitle.textContent = "Listen (Voice Command)";
        if (micBtnSub) micBtnSub.textContent = "Press spacebar or click to speak";
    }

    function toggleVoiceListening() {
        if (!recognition) {
            alert("Web Speech API is not supported in this browser. Please use Chrome, Edge, or Safari.");
            return;
        }
        if (isListening) {
            recognition.stop();
        } else {
            try {
                recognition.start();
            } catch (e) {
                // Ignore already-started errors
            }
        }
    }

    if (voiceListenBtn) voiceListenBtn.addEventListener("click", toggleVoiceListening);

    function sendVoiceCommand(transcript) {
        if (!transcript) return;

        fetch(`${API_BASE}/api/aura/voice/command`, {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({ transcript: transcript })
        })
        .then(r => r.json())
        .then(data => {
            if (data.success && data.response) {
                updateAnnouncementBanner(data.response, "INFO");
                speakText(data.response, "INFO");

                if (data.command === "START") setNavigationActiveUI(true);
                else if (data.command === "STOP") setNavigationActiveUI(false);
            }
        })
        .catch(() => {});
    }

    // --------------------------------------------------------
    // 7. KEYBOARD SHORTCUTS FOR VISUALLY IMPAIRED ACCESSIBILITY
    // --------------------------------------------------------

    window.addEventListener("keydown", function (e) {
        // Ignore if user is typing inside an input or textarea
        const activeTag = document.activeElement ? document.activeElement.tagName.toLowerCase() : "";
        if (activeTag === "input" || activeTag === "textarea") {
            if (e.key === "Escape") document.activeElement.blur();
            return;
        }

        // Space or Ctrl+Space: Voice recognition
        if (e.code === "Space" || (e.ctrlKey && e.code === "Space")) {
            e.preventDefault();
            toggleVoiceListening();
        }
        // 'R' / 'r': Repeat last announcement
        else if (e.key === "r" || e.key === "R") {
            e.preventDefault();
            repeatLastAnnouncement();
        }
        // 'D' / 'd': Describe surroundings
        else if (e.key === "d" || e.key === "D") {
            e.preventDefault();
            describeSurroundings();
        }
        // 'S' / 's': Start or Stop navigation toggle
        else if (e.key === "s" || e.key === "S") {
            e.preventDefault();
            const isOnline = (cameraFeed && cameraFeed.style.display === "block");
            if (isOnline) stopNavigation();
            else startNavigation();
        }
        // Escape: Close all open modals
        else if (e.key === "Escape") {
            closeAllModals();
        }
    });

    function closeAllModals() {
        document.querySelectorAll(".aura-modal").forEach(m => m.classList.remove("active"));
    }

    // --------------------------------------------------------
    // 8. REAL-TIME STATE & TELEMETRY POLLING
    // --------------------------------------------------------

    function pollAuraState() {
        fetch(`${API_BASE}/api/aura/state`, { headers: authHeaders() })
            .then(res => res.json())
            .then(data => {
                if (!data.success) return;

                const isOnline = (data.engine === "ONLINE" || data.status === "ONLINE");
                const isError = (data.engine === "ERROR" || data.status === "ERROR");
                const isNavActive = Boolean(data.navigation_active);

                // Update Camera & Navigation buttons state
                if (isOnline && (!cameraFeed || cameraFeed.style.display === "none")) {
                    setNavigationActiveUI(true);
                } else if (!isOnline && cameraFeed && cameraFeed.style.display === "block") {
                    setNavigationActiveUI(false);
                }

                // Check for new Spoken Announcements from Vision Engine loop
                if (data.announcement_id && data.announcement_id > lastSpokenAnnouncementId) {
                    lastSpokenAnnouncementId = data.announcement_id;
                    const text = data.last_announcement;
                    const pri = (text && text.toLowerCase().includes("danger")) ? "DANGER" :
                                (text && text.toLowerCase().includes("caution")) ? "CAUTION" : "INFO";

                    updateAnnouncementBanner(text, pri, data.last_announcement_time);
                    if (isNavActive) {
                        speakText(text, pri);
                    }
                }

                // Update Overall Safety Indicator
                const safetyCircle = document.getElementById("safetyCircle");
                const safetyCircleText = document.getElementById("safetyCircleText");
                const safetyCircleSub = document.getElementById("safetyCircleSub");
                const assistantBadge = document.getElementById("assistantSafetyBadge");

                const overallSafety = data.overall_safety || "LOW";
                if (safetyCircleText) {
                    safetyCircleText.textContent = (overallSafety === "LOW") ? "SAFE" : overallSafety;
                    if (overallSafety === "DANGER") {
                        safetyCircleText.style.color = "#FF3B30";
                        if (safetyCircle) safetyCircle.style.borderColor = "#FF3B30";
                    } else if (overallSafety === "CAUTION") {
                        safetyCircleText.style.color = "#FF9500";
                        if (safetyCircle) safetyCircle.style.borderColor = "#FF9500";
                    } else {
                        safetyCircleText.style.color = "#34C759";
                        if (safetyCircle) safetyCircle.style.borderColor = "#ded5cc";
                    }
                }
                if (safetyCircleSub) {
                    safetyCircleSub.textContent = (overallSafety === "DANGER") ? "Active Danger Alert" :
                                                (overallSafety === "CAUTION") ? "Caution Advised" : "No active threats";
                }
                if (assistantBadge) {
                    assistantBadge.textContent = overallSafety;
                    assistantBadge.className = (overallSafety === "DANGER") ? "live-badge danger" : "live-badge";
                }

                // Telemetry Detail Rows
                const telemetryEngineState = document.getElementById("telemetryEngineState");
                const telemetryObjectCount = document.getElementById("telemetryObjectCount");
                const telemetrySystemStatus = document.getElementById("telemetrySystemStatus");
                const objectsCountBadge = document.getElementById("objectsCountBadge");

                const count = data.object_count || (data.objects ? data.objects.length : 0);
                if (telemetryEngineState) telemetryEngineState.textContent = isOnline ? "Active B1" : (isError ? "Error" : "Standby");
                if (telemetryObjectCount) telemetryObjectCount.textContent = count;
                if (telemetrySystemStatus) telemetrySystemStatus.textContent = isOnline ? "Online" : (isError ? "Hardware Alert" : "Standby");
                if (objectsCountBadge) objectsCountBadge.textContent = `${count} OBJECTS`;

                // Sidebar Status
                const statusDot = document.querySelector(".system-status .status-dot");
                const statusText = document.querySelector(".system-status strong");
                if (statusDot && statusText) {
                    if (isOnline) {
                        statusDot.style.background = "#34C759";
                        statusText.textContent = "System Online";
                    } else if (isError) {
                        statusDot.style.background = "#FF3B30";
                        statusText.textContent = "Camera Alert";
                    } else {
                        statusDot.style.background = "#8E8E93";
                        statusText.textContent = "System Standby";
                    }
                }

                // Render Tracked Objects Telemetry List
                const objectsListContainer = document.getElementById("objectsListContainer");
                if (objectsListContainer) {
                    const objects = data.objects || [];
                    if (objects.length === 0) {
                        objectsListContainer.innerHTML = `
                            <p style="color:var(--muted); font-size:13px; text-align:center; padding:18px;">
                                ${isOnline ? "Camera active. No obstacles in field of view." : "Start navigation to track objects and metric depth."}
                            </p>
                        `;
                    } else {
                        let html = '';
                        objects.forEach(obj => {
                            const risk = obj.risk || "LOW";
                            const riskColor = risk === "DANGER" ? "#FF3B30" : (risk === "CAUTION" ? "#FF9500" : "#34C759");
                            const dist = obj.distance != null ? `${Number(obj.distance).toFixed(2)}m` : "Est...";
                            const pos = obj.position || "CENTER";
                            const mov = obj.movement || "STABLE";
                            const name = obj.class_name || "object";

                            html += `
                                <div style="display:flex; justify-content:space-between; align-items:center; padding:9px 12px; background:var(--cream); border-radius:8px; border-left:4px solid ${riskColor};">
                                    <div>
                                        <strong style="font-size:13px; color:var(--text); text-transform:capitalize;">${name} <small style="color:var(--muted); font-weight:normal;">#${obj.id}</small></strong>
                                        <div style="font-size:11px; color:var(--muted); margin-top:2px;">
                                            <span>${pos}</span> • <span>${mov}</span>
                                        </div>
                                    </div>
                                    <div style="text-align:right;">
                                        <strong style="font-size:14px; color:var(--text);">${dist}</strong>
                                        <div style="font-size:10px; font-weight:700; color:${riskColor}; text-transform:uppercase;">${risk}</div>
                                    </div>
                                </div>
                            `;
                        });
                        objectsListContainer.innerHTML = html;
                    }
                }
            })
            .catch(() => {});
    }

    let allRecordedEvents = [];

    function pollAuraEvents() {
        fetch(`${API_BASE}/api/aura/events`, { headers: authHeaders() })
            .then(res => res.json())
            .then(data => {
                if (!data.success || !data.events || data.events.length === 0) return;

                allRecordedEvents = data.events;

                const eventsContainer = document.getElementById("eventsContainer");
                if (eventsContainer) {
                    const recent = data.events.slice(-5).reverse();
                    let html = '<div class="events-list" style="display:flex; flex-direction:column; gap:8px; width:100%;">';
                    recent.forEach(evt => {
                        const color = evt.risk === "DANGER" ? "#FF3B30" : "#FF9500";
                        const distStr = evt.distance != null ? `${Number(evt.distance).toFixed(2)}m • ` : "";
                        html += `
                            <div style="padding:10px 14px; border-radius:8px; background:var(--cream); border-left:4px solid ${color}; display:flex; justify-content:space-between; align-items:center;">
                                <div>
                                    <strong style="font-size:13px; color:var(--text);">${evt.message || evt.object}</strong>
                                    <small style="display:block; color:var(--muted); font-size:11px; margin-top:2px;">
                                        Track #${evt.track_id} • ${distStr}${evt.position || ""} ${evt.movement || ""}
                                    </small>
                                </div>
                                <span style="font-size:11px; font-weight:700; color:${color}; text-transform:uppercase;">${evt.risk}</span>
                            </div>
                        `;
                    });
                    html += '</div>';
                    eventsContainer.innerHTML = html;
                }
            })
            .catch(() => {});
    }

    // --------------------------------------------------------
    // 9. SAFETY EVENTS AUDIT LOG MODAL
    // --------------------------------------------------------

    const eventsHistoryModal = document.getElementById("eventsHistoryModal");
    const viewAllEventsBtn = document.getElementById("viewAllEventsBtn");
    const navSafetyEventsBtn = document.getElementById("navSafetyEventsBtn");
    const closeEventsModalBtn = document.getElementById("closeEventsModalBtn");
    const closeEventsModalBackdrop = document.getElementById("closeEventsModalBackdrop");
    const modalEventsList = document.getElementById("modalEventsList");
    const eventsTotalCount = document.getElementById("eventsTotalCount");

    function renderModalEvents(filter = "ALL") {
        if (!modalEventsList) return;

        let filtered = allRecordedEvents.slice().reverse();
        if (filter !== "ALL") {
            filtered = filtered.filter(e => e.risk === filter);
        }

        if (eventsTotalCount) {
            eventsTotalCount.textContent = `Showing ${filtered.length} of ${allRecordedEvents.length} recorded events`;
        }

        if (filtered.length === 0) {
            modalEventsList.innerHTML = `<p style="text-align:center; color:var(--muted); padding:30px;">No events matching "${filter}".</p>`;
            return;
        }

        let html = '';
        filtered.forEach(evt => {
            const color = evt.risk === "DANGER" ? "#FF3B30" : "#FF9500";
            const distStr = evt.distance != null ? `${Number(evt.distance).toFixed(2)} m` : "—";
            html += `
                <div style="padding:10px 14px; border-radius:8px; background:var(--cream); border-left:4px solid ${color}; display:flex; justify-content:space-between; align-items:center;">
                    <div>
                        <strong style="font-size:13px; color:var(--text);">${evt.message || evt.object}</strong>
                        <div style="font-size:11px; color:var(--muted); margin-top:3px;">
                            <span>${evt.created_at || "Recent"}</span> • <span>Track #${evt.track_id}</span> • <span>${distStr}</span> • <span>${evt.position || ""} ${evt.movement || ""}</span>
                        </div>
                    </div>
                    <span style="font-size:11px; font-weight:700; color:${color}; text-transform:uppercase;">${evt.risk}</span>
                </div>
            `;
        });
        modalEventsList.innerHTML = html;
    }

    function toggleEventsModal(open) {
        if (!eventsHistoryModal) return;
        if (open) {
            renderModalEvents("ALL");
            eventsHistoryModal.classList.add("active");
        } else {
            eventsHistoryModal.classList.remove("active");
        }
    }

    if (viewAllEventsBtn) viewAllEventsBtn.addEventListener("click", () => toggleEventsModal(true));
    if (navSafetyEventsBtn) navSafetyEventsBtn.addEventListener("click", () => toggleEventsModal(true));
    if (closeEventsModalBtn) closeEventsModalBtn.addEventListener("click", () => toggleEventsModal(false));
    if (closeEventsModalBackdrop) closeEventsModalBackdrop.addEventListener("click", () => toggleEventsModal(false));

    document.querySelectorAll(".filter-event-btn").forEach(btn => {
        btn.addEventListener("click", function () {
            document.querySelectorAll(".filter-event-btn").forEach(b => b.classList.remove("active"));
            this.classList.add("active");
            renderModalEvents(this.getAttribute("data-filter"));
        });
    });

    // --------------------------------------------------------
    // 10. ACCESSIBLE ONBOARDING MODAL
    // --------------------------------------------------------

    const onboardingModal = document.getElementById("onboardingModal");
    const openOnboardingBtn = document.getElementById("openOnboardingBtn");
    const navAccessibilityBtn = document.getElementById("navAccessibilityBtn");
    const closeOnboardingModalBtn = document.getElementById("closeOnboardingModalBtn");
    const closeOnboardingModalBackdrop = document.getElementById("closeOnboardingModalBackdrop");
    const finishOnboardingBtn = document.getElementById("finishOnboardingBtn");
    const testAudioBtn = document.getElementById("testAudioBtn");
    const testMicBtn = document.getElementById("testMicBtn");
    const testMicFeedback = document.getElementById("testMicFeedback");

    function toggleOnboardingModal(open) {
        if (!onboardingModal) return;
        if (open) onboardingModal.classList.add("active");
        else onboardingModal.classList.remove("active");
    }

    if (openOnboardingBtn) openOnboardingBtn.addEventListener("click", () => toggleOnboardingModal(true));
    if (navAccessibilityBtn) navAccessibilityBtn.addEventListener("click", () => toggleOnboardingModal(true));
    if (closeOnboardingModalBtn) closeOnboardingModalBtn.addEventListener("click", () => toggleOnboardingModal(false));
    if (closeOnboardingModalBackdrop) closeOnboardingModalBackdrop.addEventListener("click", () => toggleOnboardingModal(false));
    if (finishOnboardingBtn) {
        finishOnboardingBtn.addEventListener("click", function () {
            toggleOnboardingModal(false);
            sessionStorage.setItem("aura_onboarding_completed", "true");
        });
    }

    if (testAudioBtn) {
        testAudioBtn.addEventListener("click", function () {
            const sampleText = "AURA audio system test. All obstacle and navigation announcements will be spoken aloud.";
            speakText(sampleText, "INFO");
        });
    }

    if (testMicBtn) {
        testMicBtn.addEventListener("click", function () {
            if (!recognition) {
                if (testMicFeedback) testMicFeedback.textContent = "Web Speech API not available in browser.";
                return;
            }
            if (testMicFeedback) testMicFeedback.textContent = "Listening... say 'Status' or 'Help'";
            toggleVoiceListening();
        });
    }

    // Auto-show onboarding tour on first visit
    if (!sessionStorage.getItem("aura_onboarding_completed")) {
        setTimeout(() => { toggleOnboardingModal(true); }, 800);
    }

    // --------------------------------------------------------
    // 11. NOTIFICATIONS MODAL
    // --------------------------------------------------------

    const notificationButton = document.getElementById("notificationButton");
    const notificationsModal = document.getElementById("notificationsModal");
    const closeNotificationsModalBtn = document.getElementById("closeNotificationsModalBtn");
    const closeNotificationsModalBackdrop = document.getElementById("closeNotificationsModalBackdrop");
    const notificationsBody = document.getElementById("notificationsBody");

    function toggleNotificationsModal(open) {
        if (!notificationsModal) return;
        if (open) {
            renderNotifications();
            notificationsModal.classList.add("active");
        } else {
            notificationsModal.classList.remove("active");
        }
    }

    function renderNotifications() {
        if (!notificationsBody) return;
        const recentDangers = allRecordedEvents.filter(e => e.risk === "DANGER").slice(-5).reverse();
        if (recentDangers.length === 0) {
            notificationsBody.innerHTML = '<p style="font-size:13px; color:var(--muted); text-align:center; padding:20px;">No recent critical safety notifications.</p>';
            return;
        }

        let html = '<div style="display:flex; flex-direction:column; gap:8px;">';
        recentDangers.forEach(d => {
            html += `
                <div style="padding:10px 12px; background:var(--cream); border-left:4px solid #FF3B30; border-radius:6px;">
                    <strong style="font-size:12px; color:var(--text);">${d.message || d.object}</strong>
                    <small style="display:block; font-size:10px; color:var(--muted); margin-top:2px;">${d.created_at || "Just now"}</small>
                </div>
            `;
        });
        html += '</div>';
        notificationsBody.innerHTML = html;
    }

    if (notificationButton) notificationButton.addEventListener("click", () => toggleNotificationsModal(true));
    if (closeNotificationsModalBtn) closeNotificationsModalBtn.addEventListener("click", () => toggleNotificationsModal(false));
    if (closeNotificationsModalBackdrop) closeNotificationsModalBackdrop.addEventListener("click", () => toggleNotificationsModal(false));

    // --------------------------------------------------------
    // 12. MODE SWITCHER TABS (MODE A vs MODE B)
    // --------------------------------------------------------

    const modeNavTab = document.getElementById("modeNavTab");
    const modeSignTab = document.getElementById("modeSignTab");

    if (modeNavTab) {
        modeNavTab.addEventListener("click", function () {
            modeNavTab.classList.add("active");
            if (modeSignTab) modeSignTab.classList.remove("active");
            window.scrollTo({ top: 0, behavior: "smooth" });
        });
    }

    if (modeSignTab) {
        modeSignTab.addEventListener("click", function () {
            modeSignTab.classList.add("active");
            if (modeNavTab) modeNavTab.classList.remove("active");
            toggleSignLanguageModal(true);
        });
    }

    // --------------------------------------------------------
    // 13. SIDEBAR NAVIGATION HOOKS
    // --------------------------------------------------------

    const navDashboardBtn = document.getElementById("navDashboardBtn");
    const navLiveDetectionBtn = document.getElementById("navLiveDetectionBtn");

    if (navDashboardBtn) {
        navDashboardBtn.addEventListener("click", function () {
            document.querySelectorAll(".nav-item").forEach(i => i.classList.remove("active"));
            navDashboardBtn.classList.add("active");
            window.scrollTo({ top: 0, behavior: "smooth" });
        });
    }

    if (navLiveDetectionBtn) {
        navLiveDetectionBtn.addEventListener("click", function () {
            document.querySelectorAll(".nav-item").forEach(i => i.classList.remove("active"));
            navLiveDetectionBtn.classList.add("active");
            const cam = document.querySelector(".camera-panel");
            if (cam) cam.scrollIntoView({ behavior: "smooth" });
        });
    }

    // --------------------------------------------------------
    // 14. SIGN LANGUAGE MODAL (ISL) & TEXT-TO-SIGN
    // --------------------------------------------------------

    const signLanguageModal = document.getElementById("signLanguageModal");
    const openSignLanguageBtn = document.getElementById("openSignLanguageBtn");
    const closeSignLanguageModalBtn = document.getElementById("closeSignLanguageModalBtn");
    const closeSignLanguageModalBackdrop = document.getElementById("closeSignLanguageModalBackdrop");
    const textToSignInput = document.getElementById("textToSignInput");
    const translateToSignBtn = document.getElementById("translateToSignBtn");
    const signCardsContainer = document.getElementById("signCardsContainer");
    const speakSignTextBtn = document.getElementById("speakSignTextBtn");
    const signLanguageStatusText = document.getElementById("signLanguageStatusText");

    function toggleSignLanguageModal(open) {
        if (!signLanguageModal) return;
        if (open) signLanguageModal.classList.add("active");
        else {
            signLanguageModal.classList.remove("active");
            if (modeNavTab && modeSignTab) {
                modeNavTab.classList.add("active");
                modeSignTab.classList.remove("active");
            }
        }
    }

    if (openSignLanguageBtn) openSignLanguageBtn.addEventListener("click", () => toggleSignLanguageModal(true));
    if (closeSignLanguageModalBtn) closeSignLanguageModalBtn.addEventListener("click", () => toggleSignLanguageModal(false));
    if (closeSignLanguageModalBackdrop) closeSignLanguageModalBackdrop.addEventListener("click", () => toggleSignLanguageModal(false));

    function convertTextToSign() {
        const text = (textToSignInput ? textToSignInput.value : "").trim();
        if (!text) return;

        if (signLanguageStatusText) signLanguageStatusText.textContent = "Translating to ISL sequence...";

        fetch(`${API_BASE}/api/aura/text-to-sign`, {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({ text: text })
        })
        .then(r => r.json())
        .then(data => {
            if (!data.success || !data.tokens) {
                if (signLanguageStatusText) signLanguageStatusText.textContent = "Translation failed.";
                return;
            }

            if (signLanguageStatusText) {
                signLanguageStatusText.textContent = `Generated ${data.tokens.length} ISL signs for "${text}"`;
            }

            if (signCardsContainer) {
                let html = '';
                data.tokens.forEach(tok => {
                    const isWord = tok.type === "word";
                    html += `
                        <div class="sign-card ${isWord ? 'word' : ''}">
                            <div style="font-size:10px; font-weight:700; letter-spacing:1px; color:var(--brown-light); text-transform:uppercase;">
                                ${tok.type}
                            </div>
                            <strong>${tok.token}</strong>
                            <small>${tok.description || ""}</small>
                            ${tok.motion ? `<div style="font-size:10px; color:var(--brown); margin-top:4px;">Motion: ${tok.motion}</div>` : ""}
                        </div>
                    `;
                });
                signCardsContainer.innerHTML = html;
            }

            if (speakSignTextBtn) {
                speakSignTextBtn.style.display = "inline-block";
                speakSignTextBtn.onclick = function () {
                    speakText(`Sign language says: ${text}`, "INFO");
                    fetch(`${API_BASE}/api/aura/sign-language/speak`, {
                        method: "POST",
                        headers: authHeaders(),
                        body: JSON.stringify({ text: text })
                    });
                };
            }
        })
        .catch(() => {
            if (signLanguageStatusText) signLanguageStatusText.textContent = "Could not convert text to sign.";
        });
    }

    if (translateToSignBtn) translateToSignBtn.addEventListener("click", convertTextToSign);
    if (textToSignInput) {
        textToSignInput.addEventListener("keydown", function (e) {
            if (e.key === "Enter") convertTextToSign();
        });
    }

    // --------------------------------------------------------
    // 15. CONTEXTUAL AI ASSISTANT MODAL
    // --------------------------------------------------------

    const assistantModal = document.getElementById("assistantModal");
    const openAssistantBtn = document.getElementById("openAssistantBtn");
    const closeAssistantModalBtn = document.getElementById("closeAssistantModalBtn");
    const closeAssistantModalBackdrop = document.getElementById("closeAssistantModalBackdrop");
    const assistantChatContainer = document.getElementById("assistantChatContainer");
    const assistantInput = document.getElementById("assistantInput");
    const assistantSendBtn = document.getElementById("assistantSendBtn");

    function toggleAssistantModal(open) {
        if (!assistantModal) return;
        if (open) {
            assistantModal.classList.add("active");
            if (assistantInput) assistantInput.focus();
        } else {
            assistantModal.classList.remove("active");
        }
    }

    if (openAssistantBtn) openAssistantBtn.addEventListener("click", () => toggleAssistantModal(true));
    if (closeAssistantModalBtn) closeAssistantModalBtn.addEventListener("click", () => toggleAssistantModal(false));
    if (closeAssistantModalBackdrop) closeAssistantModalBackdrop.addEventListener("click", () => toggleAssistantModal(false));

    function sendAssistantQuery(promptText) {
        const prompt = promptText || (assistantInput ? assistantInput.value : "").trim();
        if (!prompt) return;

        if (assistantChatContainer) {
            const userBubble = document.createElement("div");
            userBubble.className = "chat-bubble user";
            userBubble.textContent = prompt;
            assistantChatContainer.appendChild(userBubble);
            assistantChatContainer.scrollTop = assistantChatContainer.scrollHeight;
        }

        if (assistantInput) assistantInput.value = "";

        fetch(`${API_BASE}/api/aura/assistant/query`, {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({ prompt: prompt })
        })
        .then(r => r.json())
        .then(data => {
            if (assistantChatContainer) {
                const respBubble = document.createElement("div");
                const isDanger = (data.safety_level === "DANGER");
                respBubble.className = `chat-bubble assistant ${isDanger ? 'danger' : ''}`;
                respBubble.textContent = data.response || "No response received.";
                assistantChatContainer.appendChild(respBubble);
                assistantChatContainer.scrollTop = assistantChatContainer.scrollHeight;
                speakText(data.response, data.safety_level || "INFO");
            }
        })
        .catch(() => {
            if (assistantChatContainer) {
                const errBubble = document.createElement("div");
                errBubble.className = "chat-bubble assistant";
                errBubble.textContent = "Could not communicate with AURA Assistant.";
                assistantChatContainer.appendChild(errBubble);
            }
        });
    }

    if (assistantSendBtn) assistantSendBtn.addEventListener("click", () => sendAssistantQuery());
    if (assistantInput) {
        assistantInput.addEventListener("keydown", function (e) {
            if (e.key === "Enter") sendAssistantQuery();
        });
    }

    document.querySelectorAll(".quick-prompt").forEach(btn => {
        btn.addEventListener("click", function () {
            sendAssistantQuery(this.getAttribute("data-prompt"));
        });
    });

    // --------------------------------------------------------
    // 16. SETTINGS MODAL & ACCESSIBILITY CONFIGURATION
    // --------------------------------------------------------

    const settingsModal = document.getElementById("settingsModal");
    const openSettingsBtn = document.getElementById("openSettingsBtn");
    const navSettingsBtn = document.getElementById("navSettingsBtn");
    const closeSettingsModalBtn = document.getElementById("closeSettingsModalBtn");
    const closeSettingsModalBackdrop = document.getElementById("closeSettingsModalBackdrop");

    const dangerDistRange = document.getElementById("dangerDistRange");
    const dangerDistVal = document.getElementById("dangerDistVal");
    const cautionDistRange = document.getElementById("cautionDistRange");
    const cautionDistVal = document.getElementById("cautionDistVal");
    const voiceToggle = document.getElementById("voiceToggle");
    const voiceRateRange = document.getElementById("voiceRateRange");
    const voiceRateVal = document.getElementById("voiceRateVal");
    const speechVolumeRange = document.getElementById("speechVolumeRange");
    const speechVolumeVal = document.getElementById("speechVolumeVal");
    const announcementFreqRange = document.getElementById("announcementFreqRange");
    const announcementFreqVal = document.getElementById("announcementFreqVal");
    const voiceCommandsToggle = document.getElementById("voiceCommandsToggle");
    const highContrastToggle = document.getElementById("highContrastToggle");
    const largeTextToggle = document.getElementById("largeTextToggle");
    const reducedMotionToggle = document.getElementById("reducedMotionToggle");
    const signToggle = document.getElementById("signToggle");
    const saveSettingsBtn = document.getElementById("saveSettingsBtn");
    const settingsStatusMsg = document.getElementById("settingsStatusMsg");

    function applyAccessibilityThemes() {
        if (userSettings.high_contrast) document.body.classList.add("theme-high-contrast");
        else document.body.classList.remove("theme-high-contrast");

        if (userSettings.large_text) document.body.classList.add("theme-large-text");
        else document.body.classList.remove("theme-large-text");

        if (userSettings.reduced_motion) document.body.classList.add("theme-reduced-motion");
        else document.body.classList.remove("theme-reduced-motion");
    }

    function toggleSettingsModal(open) {
        if (!settingsModal) return;
        if (open) {
            loadUserSettings();
            settingsModal.classList.add("active");
        } else {
            settingsModal.classList.remove("active");
        }
    }

    if (openSettingsBtn) openSettingsBtn.addEventListener("click", () => toggleSettingsModal(true));
    if (navSettingsBtn) navSettingsBtn.addEventListener("click", () => toggleSettingsModal(true));
    if (closeSettingsModalBtn) closeSettingsModalBtn.addEventListener("click", () => toggleSettingsModal(false));
    if (closeSettingsModalBackdrop) closeSettingsModalBackdrop.addEventListener("click", () => toggleSettingsModal(false));

    // Live sliders feedback
    if (dangerDistRange && dangerDistVal) {
        dangerDistRange.addEventListener("input", () => {
            dangerDistVal.textContent = `${Number(dangerDistRange.value).toFixed(2)} m`;
        });
    }
    if (cautionDistRange && cautionDistVal) {
        cautionDistRange.addEventListener("input", () => {
            cautionDistVal.textContent = `${Number(cautionDistRange.value).toFixed(2)} m`;
        });
    }
    if (voiceRateRange && voiceRateVal) {
        voiceRateRange.addEventListener("input", () => {
            voiceRateVal.textContent = `${voiceRateRange.value} wpm`;
        });
    }
    if (speechVolumeRange && speechVolumeVal) {
        speechVolumeRange.addEventListener("input", () => {
            speechVolumeVal.textContent = `${Math.round(speechVolumeRange.value * 100)}%`;
        });
    }
    if (announcementFreqRange && announcementFreqVal) {
        announcementFreqRange.addEventListener("input", () => {
            announcementFreqVal.textContent = `${announcementFreqRange.value} s`;
        });
    }

    // Immediate theme toggle feedback
    if (highContrastToggle) {
        highContrastToggle.addEventListener("change", () => {
            userSettings.high_contrast = highContrastToggle.checked;
            applyAccessibilityThemes();
        });
    }
    if (largeTextToggle) {
        largeTextToggle.addEventListener("change", () => {
            userSettings.large_text = largeTextToggle.checked;
            applyAccessibilityThemes();
        });
    }
    if (reducedMotionToggle) {
        reducedMotionToggle.addEventListener("change", () => {
            userSettings.reduced_motion = reducedMotionToggle.checked;
            applyAccessibilityThemes();
        });
    }

    function loadUserSettings() {
        fetch(`${API_BASE}/api/settings`, { headers: authHeaders() })
            .then(r => r.json())
            .then(data => {
                if (!data.success || !data.settings) return;
                const s = data.settings;
                Object.assign(userSettings, s);

                if (dangerDistRange) {
                    dangerDistRange.value = s.danger_distance;
                    if (dangerDistVal) dangerDistVal.textContent = `${Number(s.danger_distance).toFixed(2)} m`;
                }
                if (cautionDistRange) {
                    cautionDistRange.value = s.caution_distance;
                    if (cautionDistVal) cautionDistVal.textContent = `${Number(s.caution_distance).toFixed(2)} m`;
                }
                if (voiceToggle) voiceToggle.checked = !!s.voice_enabled;
                if (voiceRateRange) {
                    voiceRateRange.value = s.voice_rate;
                    if (voiceRateVal) voiceRateVal.textContent = `${s.voice_rate} wpm`;
                }
                if (speechVolumeRange && s.speech_volume != null) {
                    speechVolumeRange.value = s.speech_volume;
                    if (speechVolumeVal) speechVolumeVal.textContent = `${Math.round(s.speech_volume * 100)}%`;
                }
                if (announcementFreqRange && s.announcement_frequency != null) {
                    announcementFreqRange.value = s.announcement_frequency;
                    if (announcementFreqVal) announcementFreqVal.textContent = `${s.announcement_frequency} s`;
                }
                if (voiceCommandsToggle) voiceCommandsToggle.checked = !!s.voice_commands_enabled;
                if (highContrastToggle) highContrastToggle.checked = !!s.high_contrast;
                if (largeTextToggle) largeTextToggle.checked = !!s.large_text;
                if (reducedMotionToggle) reducedMotionToggle.checked = !!s.reduced_motion;
                if (signToggle) signToggle.checked = !!s.sign_language_enabled;

                applyAccessibilityThemes();
            })
            .catch(() => {});
    }

    if (saveSettingsBtn) {
        saveSettingsBtn.addEventListener("click", function () {
            if (settingsStatusMsg) settingsStatusMsg.textContent = "Saving...";

            const payload = {
                danger_distance: parseFloat(dangerDistRange.value),
                caution_distance: parseFloat(cautionDistRange.value),
                voice_enabled: voiceToggle.checked,
                voice_rate: parseInt(voiceRateRange.value),
                speech_volume: speechVolumeRange ? parseFloat(speechVolumeRange.value) : 1.0,
                announcement_frequency: announcementFreqRange ? parseFloat(announcementFreqRange.value) : 10.0,
                voice_commands_enabled: voiceCommandsToggle ? voiceCommandsToggle.checked : true,
                high_contrast: highContrastToggle ? highContrastToggle.checked : false,
                large_text: largeTextToggle ? largeTextToggle.checked : false,
                reduced_motion: reducedMotionToggle ? reducedMotionToggle.checked : false,
                sign_language_enabled: signToggle ? signToggle.checked : true
            };

            fetch(`${API_BASE}/api/settings`, {
                method: "POST",
                headers: authHeaders(),
                body: JSON.stringify(payload)
            })
            .then(r => r.json())
            .then(data => {
                if (settingsStatusMsg) {
                    settingsStatusMsg.textContent = data.success ? "✓ Settings saved successfully." : "Error saving settings.";
                    setTimeout(() => { if (settingsStatusMsg) settingsStatusMsg.textContent = ""; }, 3000);
                }
                Object.assign(userSettings, payload);
                applyAccessibilityThemes();
            })
            .catch(() => {
                if (settingsStatusMsg) settingsStatusMsg.textContent = "Could not save settings.";
            });
        });
    }

    // --------------------------------------------------------
    // 17. INITIALIZATION & RECURRING POLLING
    // --------------------------------------------------------

    loadUserSettings();
    pollAuraState();
    pollAuraEvents();

    setInterval(pollAuraState, 1500);
    setInterval(pollAuraEvents, 2500);

});
