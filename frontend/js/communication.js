// ============================================================
// AURA COMMUNICATION (MODE B) — TEXT-FIRST & SIGN LANGUAGE
// Visual alerts, ISL recognition, sentence builder, text-to-sign
// ============================================================

document.addEventListener("DOMContentLoaded", function () {
    const API_BASE = "http://127.0.0.1:5000";

    // DOM Elements
    const alertBanner = document.getElementById("alertBanner");
    const signVideoFeed = document.getElementById("signVideoFeed");
    const currentSignWord = document.getElementById("currentSignWord");
    const confidenceFill = document.getElementById("confidenceFill");

    const sentenceBox = document.getElementById("sentenceBox");
    const btnSpace = document.getElementById("btnSpace");
    const btnBackspace = document.getElementById("btnBackspace");
    const btnClear = document.getElementById("btnClear");
    const btnSpeak = document.getElementById("btnSpeak");
    const speakFeedback = document.getElementById("speakFeedback");

    const textToSignInput = document.getElementById("textToSignInput");
    const btnConvert = document.getElementById("btnConvert");
    const signCardsContainer = document.getElementById("signCardsContainer");
    const dictionaryTagsContainer = document.getElementById("dictionaryTagsContainer");

    let currentSentence = "";
    let pollInterval = null;

    // Token
    const token = sessionStorage.getItem("aura_token") || "";

    function getAuthHeaders() {
        const headers = { "Content-Type": "application/json" };
        if (token) {
            headers["Authorization"] = `Bearer ${token}`;
        }
        return headers;
    }

    // ========================================================
    // VIDEO FEED
    // ========================================================
    function startVideoFeed() {
        if (signVideoFeed) {
            const streamUrl = `${API_BASE}/api/aura/sign-language/video_feed${token ? `?token=${encodeURIComponent(token)}` : ''}`;
            signVideoFeed.src = streamUrl;
        }
    }

    // ========================================================
    // VISUAL SAFETY & TELEMETRY MONITORING
    // ========================================================
    function startStatePolling() {
        if (pollInterval) clearInterval(pollInterval);
        pollInterval = setInterval(fetchTelemetry, 1500);
        fetchTelemetry();
    }

    async function fetchTelemetry() {
        try {
            const res = await fetch(`${API_BASE}/api/aura/state`, {
                headers: getAuthHeaders()
            });
            if (!res.ok) return;
            const state = await res.json();

            // High-contrast visual safety banner
            if (state.overall_safety === "DANGER") {
                alertBanner.className = "visual-alert-banner danger";
                alertBanner.textContent = "⚠ URGENT SAFETY ALERT: OBSTACLE CRITICALLY CLOSE IN PATH ⚠";
            } else if (state.overall_safety === "CAUTION") {
                alertBanner.className = "visual-alert-banner caution";
                alertBanner.textContent = "▲ CAUTION: APPROACHING HAZARD DETECTED ▲";
            } else {
                alertBanner.className = "visual-alert-banner";
                alertBanner.textContent = "";
            }
        } catch (e) {
            // Silently swallow
        }
    }

    async function fetchISLState() {
        try {
            const res = await fetch(
                `${API_BASE}/api/aura/sign-language/state`,
                { headers: getAuthHeaders() }
            );
            if (!res.ok) throw new Error(`ISL status HTTP ${res.status}`);

            const data = await res.json();
            const label = data.hand_detected
                ? `${data.current_sign} · ${data.status}`
                : data.status.replaceAll("_", " ");

            setCurrentDetectedSign(
                label,
                Math.max(0, Math.min(100, (data.confidence || 0) * 100))
            );

            // Automatic sentence building: synchronize with engine sentence
            if (data.sentence !== undefined && data.sentence !== null) {
                if (data.sentence && data.sentence !== currentSentence) {
                    currentSentence = data.sentence;
                    updateSentenceDisplay();
                }
            }
        } catch (error) {
            setCurrentDetectedSign("RECOGNITION UNAVAILABLE", 0);
            console.warn("ISL state unavailable:", error);
        }
    }

    // ========================================================
    // LOAD SUPPORTED ISL SIGNS
    // ========================================================
    async function loadSupportedSigns() {
        try {
            const res = await fetch(`${API_BASE}/api/aura/sign-language`, {
                headers: getAuthHeaders()
            });
            const data = await res.json();
            if (res.ok && data.supported_signs && dictionaryTagsContainer) {
                dictionaryTagsContainer.innerHTML = "";
                data.supported_signs.forEach(sign => {
                    const tag = document.createElement("button");
                    tag.type = "button";
                    tag.className = "dict-tag";
                    tag.textContent = sign;
                    tag.setAttribute("aria-label", `Insert sign ${sign}`);
                    tag.addEventListener("click", () => {
                        appendSign(sign);
                    });
                    dictionaryTagsContainer.appendChild(tag);
                });
            }
        } catch (e) {
            console.warn("Could not load supported signs:", e);
        }
    }

    function setCurrentDetectedSign(sign, confidence) {
        if (currentSignWord) {
            currentSignWord.textContent = sign;
        }
        if (confidenceFill) {
            confidenceFill.style.width = `${confidence}%`;
        }
    }

    // ========================================================
    // SENTENCE BUILDER
    // ========================================================
    function appendSign(sign) {
        if (!sign) return;
        if (currentSentence.length > 0 && !currentSentence.endsWith(" ")) {
            currentSentence += " ";
        }
        currentSentence += sign;
        updateSentenceDisplay();
    }

    function updateSentenceDisplay() {
        if (sentenceBox) {
            sentenceBox.textContent = currentSentence;
        }
    }

    btnSpace.addEventListener("click", () => {
        currentSentence += " ";
        updateSentenceDisplay();
    });

    btnBackspace.addEventListener("click", () => {
        const words = currentSentence.trimEnd().split(" ");
        words.pop();
        currentSentence = words.join(" ");
        updateSentenceDisplay();
    });

    btnClear.addEventListener("click", async () => {
        currentSentence = "";
        updateSentenceDisplay();
        try {
            await fetch(`${API_BASE}/api/aura/sign-language/clear`, {
                method: "POST",
                headers: getAuthHeaders(),
                body: JSON.stringify({})
            });
        } catch (_) {}
    });

    btnSpeak.addEventListener("click", async () => {
        const textToSpeak = currentSentence.trim();
        if (!textToSpeak) {
            showSpeakFeedback("Please build or select words before speaking.");
            return;
        }

        showSpeakFeedback("Speaking through audio speaker...");
        try {
            const res = await fetch(`${API_BASE}/api/aura/sign-language/speak`, {
                method: "POST",
                headers: getAuthHeaders(),
                body: JSON.stringify({ text: textToSpeak })
            });
            const data = await res.json();
            if (res.ok && data.success) {
                showSpeakFeedback(`Spoken aloud: "${textToSpeak}"`);
            } else {
                showSpeakFeedback("Speech playback error.");
            }
        } catch (e) {
            showSpeakFeedback("Could not trigger speech.");
        }
    });

    function showSpeakFeedback(msg) {
        if (speakFeedback) {
            speakFeedback.textContent = msg;
            setTimeout(() => {
                speakFeedback.textContent = "";
            }, 4000);
        }
    }

    // ========================================================
    // TEXT-TO-SIGN CONVERSION
    // ========================================================
    const ISL_ICONS = {
        "A": "✊", "B": "✋", "C": "🤏", "D": "☝", "E": "✊",
        "F": "👌", "G": "👈", "H": "✌", "I": "🤙", "J": "🤙",
        "K": "✌", "L": "👆", "M": "✊", "N": "✊", "O": "👌",
        "P": "👇", "Q": "👇", "R": "🤞", "S": "👊", "T": "✊",
        "U": "✌", "V": "✌", "W": "🖖", "X": "☝", "Y": "🤙", "Z": "👉",
        "HELLO": "👋", "YES": "👍", "STOP": "✋", "WATER": "💧", "OK": "👌"
    };

    async function handleTextToSign() {
        const query = textToSignInput.value.trim();
        if (!query) return;

        signCardsContainer.innerHTML = "<p style='color: var(--text-muted);'>Translating text to sign visual cards...</p>";

        try {
            const res = await fetch(`${API_BASE}/api/aura/text-to-sign`, {
                method: "POST",
                headers: getAuthHeaders(),
                body: JSON.stringify({ text: query })
            });
            const data = await res.json();

            if (res.ok && data.tokens && Array.isArray(data.tokens)) {
                renderSignCards(data.tokens);
            } else {
                renderClientFingerspelling(query);
            }
        } catch (e) {
            renderClientFingerspelling(query);
        }
    }

    function renderSignCards(tokens) {
        signCardsContainer.innerHTML = "";
        tokens.forEach(item => {
            const card = document.createElement("div");
            card.className = "sign-card";
            const wordOrLetter = item.token || item.char || item;
            const icon = ISL_ICONS[String(wordOrLetter).toUpperCase()] || "✋";
            const type = item.type || "ISL";

            card.innerHTML = `
                <div class="sign-icon">${icon}</div>
                <div class="sign-letter">${wordOrLetter}</div>
                <div class="sign-note">${type}</div>
            `;
            signCardsContainer.appendChild(card);
        });
    }

    function renderClientFingerspelling(text) {
        signCardsContainer.innerHTML = "";
        const clean = text.toUpperCase().replace(/[^A-Z0-9 ]/g, "");
        for (let char of clean) {
            if (char === " ") continue;
            const card = document.createElement("div");
            card.className = "sign-card";
            const icon = ISL_ICONS[char] || "✋";

            card.innerHTML = `
                <div class="sign-icon">${icon}</div>
                <div class="sign-letter">${char}</div>
                <div class="sign-note">ISL LETTER</div>
            `;
            signCardsContainer.appendChild(card);
        }
    }

    btnConvert.addEventListener("click", handleTextToSign);
    let textDebounceTimer = null;
    textToSignInput.addEventListener("input", () => {
        clearTimeout(textDebounceTimer);
        textDebounceTimer = setTimeout(handleTextToSign, 120);
    });
    textToSignInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
            handleTextToSign();
        }
    });

    // Initialize
    startVideoFeed();
    startStatePolling();
    loadSupportedSigns();
    fetchISLState();
    setInterval(fetchISLState, 700);
    setCurrentDetectedSign("READY", 100);
});
