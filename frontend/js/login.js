// ============================================================
// AURA LOGIN
// ============================================================

document.addEventListener("DOMContentLoaded", function () {

    // --------------------------------------------------------
    // ELEMENTS
    // --------------------------------------------------------

    const loginForm = document.getElementById("loginForm");
    const usernameInput = document.getElementById("username");
    const passwordInput = document.getElementById("password");

    const showPassword = document.getElementById("showPassword");

    const loginMessage = document.getElementById("loginMessage");

    const faceLoginButton =
        document.getElementById("faceLoginButton");

    const createAccountButton =
        document.getElementById("createAccountButton");


    // --------------------------------------------------------
    // SHOW / HIDE PASSWORD
    // --------------------------------------------------------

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


    // --------------------------------------------------------
    // USERNAME + PASSWORD LOGIN
    // --------------------------------------------------------

    if (loginForm) {

        loginForm.addEventListener("submit", async function (event) {

            event.preventDefault();

            const username =
                usernameInput.value.trim();

            const password =
                passwordInput.value;


            // ------------------------------------------------
            // VALIDATION
            // ------------------------------------------------

            if (!username || !password) {

                loginMessage.textContent =
                    "Please enter your User ID and password.";

                return;
            }


            loginMessage.textContent =
                "Signing you in...";


            try {

                // ------------------------------------------------
                // BACKEND REQUEST
                // ------------------------------------------------

                const response = await fetch(
                    "http://127.0.0.1:5000/api/login",
                    {
                        method: "POST",

                        headers: {
                            "Content-Type": "application/json"
                        },

                        body: JSON.stringify({
                            username: username,
                            password: password
                        })
                    }
                );


                const data =
                    await response.json();


                console.log(
                    "AURA LOGIN RESPONSE:",
                    data
                );


                // ------------------------------------------------
                // SUCCESS
                // ------------------------------------------------

                if (response.ok && data.success) {

                    const user = data.user;


                    // Save user information

                    sessionStorage.setItem(
                        "aura_user_id",
                        String(user.id)
                    );

                    sessionStorage.setItem(
                        "aura_user_full_name",
                        user.full_name || ""
                    );

                    sessionStorage.setItem(
                        "aura_user_username",
                        user.username || ""
                    );

                    sessionStorage.setItem(
                        "aura_user_email",
                        user.email || ""
                    );

                    sessionStorage.setItem(
                        "aura_user_phone",
                        user.phone || ""
                    );


                    console.log(
                        "AURA: Login successful."
                    );

                    console.log(
                        "AURA: Redirecting to dashboard..."
                    );


                    loginMessage.textContent =
                        "Login successful.";


                    // ------------------------------------------------
                    // DASHBOARD REDIRECT
                    // ------------------------------------------------

                    window.location.replace(
                        "./dashboard.html"
                    );

                    return;

                }


                // ------------------------------------------------
                // LOGIN FAILED
                // ------------------------------------------------

                loginMessage.textContent =
                    data.message ||
                    "Invalid User ID or password.";


            } catch (error) {

                console.error(
                    "AURA LOGIN ERROR:",
                    error
                );

                loginMessage.textContent =
                    "Could not connect to AURA backend.";

            }

        });

    }


    // --------------------------------------------------------
    // FACE LOGIN
    // --------------------------------------------------------

    if (faceLoginButton) {

        faceLoginButton.addEventListener(
            "click",
            function () {

                window.location.href =
                    "./face_login.html";

            }
        );

    }


    // --------------------------------------------------------
    // CREATE ACCOUNT
    // --------------------------------------------------------

    if (createAccountButton) {

        createAccountButton.addEventListener(
            "click",
            function () {

                window.location.href =
                    "./register.html";

            }
        );

    }

});
