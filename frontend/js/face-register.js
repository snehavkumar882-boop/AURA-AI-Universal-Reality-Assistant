document.addEventListener("DOMContentLoaded", async () => {

    const video =
        document.getElementById("camera");

    const scanButton =
        document.getElementById("startScan");

    const cameraStatus =
        document.getElementById("cameraStatus");

    const faceMessage =
        document.getElementById("faceMessage");

    const backButton =
        document.getElementById("backButton");


    let stream = null;

    let registrationComplete = false;


    // ==========================================
    // START CAMERA
    // ==========================================

    async function startCamera() {

        try {

            stream =
                await navigator.mediaDevices.getUserMedia({

                    video: {
                        facingMode: "user",
                        width: { ideal: 1280 },
                        height: { ideal: 720 }
                    },

                    audio: false

                });


            video.srcObject = stream;

            await video.play();


            cameraStatus.textContent =
                "CAMERA READY";

            faceMessage.textContent =
                "Position your face inside the frame.";

            scanButton.disabled = false;


        } catch (error) {

            console.error(error);


            cameraStatus.textContent =
                "CAMERA ERROR";

            faceMessage.textContent =
                "Please allow camera access in Safari.";

            scanButton.disabled = true;

        }

    }


    // ==========================================
    // STOP CAMERA
    // ==========================================

    function stopCamera() {

        if (!stream) {
            return;
        }


        stream.getTracks().forEach(track => {

            track.stop();

        });


        stream = null;

    }


    // ==========================================
    // REGISTER FACE
    // ==========================================

    scanButton.addEventListener("click", async () => {


        if (registrationComplete) {
            return;
        }


        scanButton.disabled = true;

        scanButton.textContent =
            "Scanning...";


        cameraStatus.textContent =
            "SCANNING...";


        faceMessage.textContent =
            "Hold still while AURA registers your face.";


        await new Promise(resolve =>
            setTimeout(resolve, 1000)
        );


        if (
            !video.videoWidth ||
            !video.videoHeight
        ) {

            cameraStatus.textContent =
                "CAMERA ERROR";

            faceMessage.textContent =
                "Camera is not ready. Please try again.";

            scanButton.disabled = false;

            scanButton.textContent =
                "Register Face";

            return;

        }


        // ==========================================
        // CAPTURE IMAGE
        // ==========================================

        const canvas =
            document.createElement("canvas");


        canvas.width =
            video.videoWidth;

        canvas.height =
            video.videoHeight;


        const context =
            canvas.getContext("2d");


        context.drawImage(
            video,
            0,
            0,
            canvas.width,
            canvas.height
        );


        const image =
            canvas.toDataURL(
                "image/jpeg",
                0.90
            );


        // ==========================================
        // GET REGISTERED USER
        // ==========================================

        const userId =
            sessionStorage.getItem(
                "aura_registration_user_id"
            );


        const username =
            sessionStorage.getItem(
                "aura_registration_username"
            );


        if (!userId) {

            cameraStatus.textContent =
                "ACCOUNT NOT FOUND";

            faceMessage.textContent =
                "Please return to registration and create your account first.";

            scanButton.disabled = false;

            scanButton.textContent =
                "Register Face";

            stopCamera();

            return;

        }


        // ==========================================
        // SEND TO BACKEND
        // ==========================================

        try {

            const response =
                await fetch(
                    "http://127.0.0.1:5000/api/face/register",
                    {

                        method: "POST",

                        headers: {
                            "Content-Type":
                                "application/json"
                        },

                        body: JSON.stringify({

                            user_id: userId,

                            username: username,

                            image: image

                        })

                    }
                );


            const data =
                await response.json();


            if (
                !response.ok ||
                !data.success
            ) {

                throw new Error(
                    data.message ||
                    "Face registration failed."
                );

            }


            // ==========================================
            // SUCCESS
            // ==========================================

            registrationComplete = true;


            sessionStorage.setItem(
                "aura_face_registered",
                "true"
            );


            stopCamera();


            cameraStatus.textContent =
                "FACE REGISTERED ✓";


            faceMessage.textContent =
                "Your Face ID has been registered successfully.";


            faceMessage.className =
                "message success";


            scanButton.disabled = true;


            scanButton.textContent =
                "Registration Complete ✓";


            backButton.disabled = true;


            // Go back to login ONCE

            setTimeout(() => {

                window.location.replace(
                    "./index.html"
                );

            }, 1800);


        } catch (error) {

            console.error(error);


            cameraStatus.textContent =
                "REGISTRATION FAILED";


            faceMessage.textContent =
                error.message ||
                "Unable to register your face.";


            faceMessage.className =
                "message error";


            scanButton.disabled = false;


            scanButton.textContent =
                "Try Again";

        }

    });


    // ==========================================
    // BACK
    // ==========================================

    backButton.addEventListener("click", () => {

        if (registrationComplete) {
            return;
        }


        stopCamera();


        window.location.replace(
            "./register.html"
        );

    });


    // ==========================================
    // CLEAN CAMERA
    // ==========================================

    window.addEventListener(
        "beforeunload",
        () => {

            stopCamera();

        }
    );


    // ==========================================
    // START
    // ==========================================

    scanButton.disabled = true;

    await startCamera();

});
