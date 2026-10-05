const registerForm = document.getElementById("registerForm");

const fullNameInput = document.getElementById("fullName");
const usernameInput = document.getElementById("username");
const emailInput = document.getElementById("email");

const passwordInput = document.getElementById("password");
const confirmPasswordInput = document.getElementById("confirmPassword");

const phoneInput = document.getElementById("phone");
const profilePictureInput = document.getElementById("profilePicture");
const profilePreview = document.getElementById("profilePreview");

const registerMessage = document.getElementById("registerMessage");
const registerButton = document.getElementById("registerButton");

const showPassword = document.getElementById("showPassword");
const showConfirmPassword = document.getElementById("showConfirmPassword");

const backButton = document.getElementById("backButton");
const loginButton = document.getElementById("loginButton");


/* --------------------------------------------------
   SHOW / HIDE PASSWORD
-------------------------------------------------- */

showPassword.addEventListener("click", () => {

    if (passwordInput.type === "password") {

        passwordInput.type = "text";
        showPassword.textContent = "Hide";

    } else {

        passwordInput.type = "password";
        showPassword.textContent = "Show";

    }

});


showConfirmPassword.addEventListener("click", () => {

    if (confirmPasswordInput.type === "password") {

        confirmPasswordInput.type = "text";
        showConfirmPassword.textContent = "Hide";

    } else {

        confirmPasswordInput.type = "password";
        showConfirmPassword.textContent = "Show";

    }

});


/* --------------------------------------------------
   PROFILE PICTURE PREVIEW
-------------------------------------------------- */

profilePictureInput.addEventListener("change", () => {

    const file = profilePictureInput.files[0];

    if (!file) {
        return;
    }

    const reader = new FileReader();

    reader.onload = (event) => {

        profilePreview.innerHTML = "";

        const image = document.createElement("img");

        image.src = event.target.result;

        image.alt = "Profile preview";

        profilePreview.appendChild(image);

    };

    reader.readAsDataURL(file);

});


/* --------------------------------------------------
   CREATE ACCOUNT
-------------------------------------------------- */

registerForm.addEventListener("submit", async (event) => {

    event.preventDefault();


    /* Clear previous message */

    registerMessage.textContent = "";


    /* Read values */

    const fullName = fullNameInput.value.trim();
    const username = usernameInput.value.trim();
    const email = emailInput.value.trim();

    const password = passwordInput.value;
    const confirmPassword = confirmPasswordInput.value;

    const phone = phoneInput.value.trim();


    /* ------------------------------------------------
       VALIDATION
    ------------------------------------------------ */

    if (!fullName) {

        registerMessage.textContent =
            "Please enter your full name.";

        return;
    }


    if (!username) {

        registerMessage.textContent =
            "Please choose a User ID.";

        return;
    }


    if (!email) {

        registerMessage.textContent =
            "Please enter your email address.";

        return;
    }


    if (!password) {

        registerMessage.textContent =
            "Please create a password.";

        return;
    }


    if (password.length < 6) {

        registerMessage.textContent =
            "Password must contain at least 6 characters.";

        return;
    }


    if (password !== confirmPassword) {

        registerMessage.textContent =
            "Passwords do not match.";

        return;
    }


    if (!phone) {

        registerMessage.textContent =
            "Please enter your phone number.";

        return;
    }


    /* ------------------------------------------------
       PROFILE PICTURE
    ------------------------------------------------ */

    let profilePicture = null;

    const profileFile = profilePictureInput.files[0];


    if (profileFile) {

        profilePicture = await new Promise((resolve, reject) => {

            const reader = new FileReader();

            reader.onload = () => {
                resolve(reader.result);
            };

            reader.onerror = () => {
                reject(new Error("Unable to read profile picture."));
            };

            reader.readAsDataURL(profileFile);

        });

    }


    /* ------------------------------------------------
       SEND TO FLASK
    ------------------------------------------------ */

    registerButton.disabled = true;
    registerButton.textContent = "Creating Account...";


    try {

        const response = await fetch(
            "http://127.0.0.1:5000/api/register",
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({

                    full_name: fullName,

                    username: username,

                    email: email,

                    password: password,

                    phone: phone,

                    profile_picture: profilePicture

                })
            }
        );


        const data = await response.json();


        if (!response.ok || !data.success) {

            throw new Error(
                data.message || "Account creation failed."
            );

        }


        /* ------------------------------------------------
           SAVE REGISTRATION INFORMATION
        ------------------------------------------------ */

        sessionStorage.setItem(
            "aura_registration_user_id",
            data.user.id
        );

        sessionStorage.setItem(
            "aura_registration_username",
            data.user.username
        );

        sessionStorage.setItem(
            "aura_registration_name",
            data.user.full_name
        );


        /* Success */

        registerMessage.textContent =
            "Account created successfully ✓";


        registerButton.textContent =
            "Account Created ✓";


        /*
         * Move to Face Registration.
         */

        setTimeout(() => {

            window.location.href = "./face_register.html";

        }, 1000);


    } catch (error) {

        console.error(error);

        registerMessage.textContent =
            error.message || "Something went wrong.";

        registerButton.disabled = false;

        registerButton.textContent =
            "Create Account";

    }

});


/* --------------------------------------------------
   BACK TO LOGIN
-------------------------------------------------- */

backButton.addEventListener("click", () => {

    window.location.href = "./index.html";

});


/* --------------------------------------------------
   LOGIN
-------------------------------------------------- */

loginButton.addEventListener("click", () => {

    window.location.href = "./index.html";

});
