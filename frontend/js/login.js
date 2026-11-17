// ============================================================
// AURA ENTRY PORTAL & LOGIN CONTROLLER
// Mode selection, spoken orientation, accessible auth
// ============================================================

document.addEventListener("DOMContentLoaded", function () {
    const API_BASE = "http://127.0.0.1:5000";

    // Elements
    const audioIntroBtn = document.getElementById("audioIntroBtn");
    const portalAriaLive = document.getElementById("portalAriaLive");
    const loggedInPanel = document.getElementById("loggedInPanel");
    const sessionGreeting = document.getElementById("sessionGreeting");
    const portalLogoutBtn = document.getElementById("portalLogoutBtn");
    const authSection = document.getElementById("authSection");

    const loginForm = document.getElementById("loginForm");
    const usernameInput = document.getElementById("username");
    const passwordInput = document.getElementById("password");
    const showPassword = document.getElementById("showPassword");
    const loginMessage = document.getElementById("loginMessage");
    const faceLoginButton = document.getElementById("faceLoginButton");
    const createAccountButton = document.getElementById("createAccountButton");

    // ========================================================
    // SPOKEN AUDIO ORIENTATION GUIDE
    // ========================================================
    const ORIENTATION_SPEECH = 
        "Welcome to AURA, your AI Universal Reality Assistant. " +
        "You have two accessibility modes available. " +
        "Press 1 or N for AURA Navigation, a voice-first experience designed for visually impaired users with spoken spatial awareness, obstacle distances, and hazard alerts. " +
        "Press 2 or C for AURA Communication, a visual interface with zero audio reliance for deaf and non-speaking users, featuring Indian Sign Language recognition, a sentence builder with voice output, and text-to-sign dictionary. " +
        "Or press L to sign in to your personalized profile.";

    function speakOrientation() {
        if (portalAriaLive) {
            portalAriaLive.textContent = ORIENTATION_SPEECH;
        }
        if ("speechSynthesis" in window) {
            window.speechSynthesis.cancel();
            const utterance = new SpeechSynthesisUtterance(ORIENTATION_SPEECH);
            utterance.rate = 1.05;
            window.speechSynthesis.speak(utterance);
        }
    }

    if (audioIntroBtn) {
        audioIntroBtn.addEventListener("click", speakOrientation);
    }

    // ========================================================
    // CHECK CURRENT SESSION STATE
    // ========================================================
    function checkCurrentSession() {
        const token = sessionStorage.getItem("aura_token");
        const fullName = sessionStorage.getItem("aura_user_full_name") || sessionStorage.getItem("aura_user_username");

        if (token && fullName) {
            if (loggedInPanel) {
                loggedInPanel.style.display = "flex";
                sessionGreeting.textContent = `Welcome back, ${fullName}!`;
            }
            if (authSection) {
                authSection.style.display = "none";
            }
        } else {
            if (loggedInPanel) loggedInPanel.style.display = "none";
            if (authSection) authSection.style.display = "block";
        }
    }
    checkCurrentSession();

    if (portalLogoutBtn) {
        portalLogoutBtn.addEventListener("click", function () {
            sessionStorage.clear();
            checkCurrentSession();
            if (loginMessage) loginMessage.textContent = "Signed out successfully.";
            if ("speechSynthesis" in window) {
                window.speechSynthesis.speak(new SpeechSynthesisUtterance("You have been signed out."));
            }
        });
    }

    // ========================================================
    // SHOW / HIDE PASSWORD
    // ========================================================
    if (showPassword && passwordInput) {
        showPassword.addEventListener("click", function () {
            if (passwordInput.type === "password") {
                passwordInput.type = "text";
                showPassword.textContent = "Hide";
            } else {
                passwordInput.type = "password";
                showPassword.textContent = "Show";
            }
        });
    }

    // ========================================================
    // USERNAME + PASSWORD LOGIN
    // ========================================================
    if (loginForm) {
        loginForm.addEventListener("submit", async function (event) {
            event.preventDefault();

            const username = usernameInput.value.trim();
            const password = passwordInput.value;

            if (!username || !password) {
                loginMessage.textContent = "Please enter your User ID and password.";
                return;
            }

            loginMessage.textContent = "Signing you in...";
            loginMessage.style.color = "var(--brown)";

            try {
                const response = await fetch(`${API_BASE}/api/login`, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        username: username,
                        password: password
                    })
                });

                const data = await response.json();

                if (response.ok && data.success) {
                    const user = data.user;

                    sessionStorage.setItem("aura_user_id", String(user.id));
                    sessionStorage.setItem("aura_user_full_name", user.full_name || "");
                    sessionStorage.setItem("aura_user_username", user.username || "");
                    sessionStorage.setItem("aura_user_email", user.email || "");
                    sessionStorage.setItem("aura_user_phone", user.phone || "");

                    if (data.token) {
                        sessionStorage.setItem("aura_token", data.token);
                    }

                    loginMessage.textContent = "Login successful. Welcome back!";
                    loginMessage.style.color = "#16a34a";

                    if ("speechSynthesis" in window) {
                        window.speechSynthesis.speak(new SpeechSynthesisUtterance(`Welcome back ${user.full_name || user.username}.`));
                    }

                    setTimeout(() => {
                        checkCurrentSession();
                    }, 600);
                } else {
                    loginMessage.textContent = data.message || "Invalid User ID or password.";
                    loginMessage.style.color = "#dc2626";
                }
            } catch (error) {
                console.error("AURA LOGIN ERROR:", error);
                loginMessage.textContent = "Unable to reach AURA server. Please ensure backend is running.";
                loginMessage.style.color = "#dc2626";
            }
        });
    }

    // ========================================================
    // NAVIGATION LINKS
    // ========================================================
    if (faceLoginButton) {
        faceLoginButton.addEventListener("click", function () {
            window.location.href = "face_login.html";
        });
    }

    if (createAccountButton) {
        createAccountButton.addEventListener("click", function () {
            window.location.href = "register.html";
        });
    }

    // ========================================================
    // ACCESSIBLE KEYBOARD SHORTCUTS
    // ========================================================
    document.addEventListener("keydown", function (e) {
        if (["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) {
            return;
        }

        const key = e.key.toLowerCase();
        if (key === "1" || key === "n") {
            window.location.href = "navigation.html";
        } else if (key === "2" || key === "c") {
            window.location.href = "communication.html";
        } else if (key === "a") {
            e.preventDefault();
            speakOrientation();
        } else if (key === "l") {
            e.preventDefault();
            if (usernameInput) usernameInput.focus();
        }
    });
});
