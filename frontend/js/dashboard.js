// ============================================================
// AURA DASHBOARD
// ============================================================


// ============================================================
// LOAD USER DATA
// ============================================================

document.addEventListener("DOMContentLoaded", function () {

    const userName = sessionStorage.getItem("aura_user_full_name");
    const username = sessionStorage.getItem("aura_user_username");
    const profilePicture = sessionStorage.getItem("aura_user_profile_picture");


    // --------------------------------------------------------
    // CHECK LOGIN
    // --------------------------------------------------------

    if (!userName && !username) {

        window.location.href = "./index.html";

        return;
    }


    // --------------------------------------------------------
    // USER NAME
    // --------------------------------------------------------

    const userNameElement =
        document.getElementById("userName");

    const welcomeNameElement =
        document.getElementById("welcomeName");

    const usernameElement =
        document.getElementById("userUsername");


    if (userNameElement) {

        userNameElement.textContent =
            userName || "User";
    }


    if (welcomeNameElement) {

        // Show only first name in welcome message

        const firstName =
            (userName || "User").split(" ")[0];

        welcomeNameElement.textContent =
            firstName;
    }


    if (usernameElement) {

        usernameElement.textContent =
            username ? "@" + username : "User";
    }


    // --------------------------------------------------------
    // PROFILE PICTURE
    // --------------------------------------------------------

    const profileElement =
        document.getElementById("profilePicture");


    if (profileElement && profilePicture) {

        profileElement.style.backgroundImage =
            `url("${profilePicture}")`;

        profileElement.style.backgroundSize =
            "cover";

        profileElement.style.backgroundPosition =
            "center";

        profileElement.style.fontSize =
            "0";

    } else if (profileElement) {

        // ----------------------------------------------------
        // FALLBACK INITIALS
        // ----------------------------------------------------

        const name =
            userName || "User";

        const words =
            name.trim().split(" ");

        let initials = "";

        if (words.length >= 2) {

            initials =
                words[0].charAt(0) +
                words[words.length - 1].charAt(0);

        } else {

            initials =
                name.substring(0, 2);

        }

        profileElement.textContent =
            initials.toUpperCase();
    }


    // --------------------------------------------------------
    // CURRENT DATE
    // --------------------------------------------------------

    const dateElement =
        document.getElementById("currentDate");


    if (dateElement) {

        const today =
            new Date();

        const options = {

            day: "numeric",

            month: "long",

            year: "numeric"

        };

        dateElement.textContent =
            today.toLocaleDateString(
                "en-IN",
                options
            );
    }


    // --------------------------------------------------------
    // LOGOUT
    // --------------------------------------------------------

    const logoutButton =
        document.getElementById("logoutButton");


    if (logoutButton) {

        logoutButton.addEventListener(
            "click",
            function () {

                // Remove AURA login data

                sessionStorage.removeItem(
                    "aura_user_id"
                );

                sessionStorage.removeItem(
                    "aura_user_full_name"
                );

                sessionStorage.removeItem(
                    "aura_user_username"
                );

                sessionStorage.removeItem(
                    "aura_user_email"
                );

                sessionStorage.removeItem(
                    "aura_user_phone"
                );

                sessionStorage.removeItem(
                    "aura_user_profile_picture"
                );

                // Return to login

                window.location.href =
                    "./index.html";

            }
        );

    }


    // --------------------------------------------------------
    // START CAMERA BUTTON
    // --------------------------------------------------------

    const startCameraButton =
        document.getElementById(
            "startCameraButton"
        );


    if (startCameraButton) {

        startCameraButton.addEventListener(
            "click",
            function () {

                alert(
                    "Live AI detection will be connected next."
                );

            }
        );

    }


});
