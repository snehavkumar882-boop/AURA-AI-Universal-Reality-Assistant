// ============================================================
// AURA FACE LOGIN
// ============================================================

document.addEventListener("DOMContentLoaded", function () {

    const camera =
        document.getElementById("camera");

    const startScan =
        document.getElementById("startScan");

    const cameraStatus =
        document.getElementById("cameraStatus");

    const faceMessage =
        document.getElementById("faceMessage");

    const backButton =
        document.getElementById("backButton");


    let stream = null;


    // ========================================================
    // START CAMERA
    // ========================================================

    async function startCamera() {

        try {

            stream =
                await navigator.mediaDevices.getUserMedia({
                    video: {
                        facingMode: "user"
                    },
                    audio: false
                });


            camera.srcObject = stream;


            if (cameraStatus) {
                cameraStatus.textContent =
                    "Camera ready";
            }


            if (startScan) {
                startScan.disabled = false;
            }


        } catch (error) {

            console.error(
                "Camera error:",
                error
            );


            if (cameraStatus) {
                cameraStatus.textContent =
                    "Camera unavailable";
            }


            if (faceMessage) {
                faceMessage.textContent =
                    "Please allow camera access and try again.";
            }

        }

    }


    // ========================================================
    // CAPTURE CAMERA FRAME
    // ========================================================

    function captureImage() {

        const canvas =
            document.createElement("canvas");


        canvas.width =
            camera.videoWidth;


        canvas.height =
            camera.videoHeight;


        const context =
            canvas.getContext("2d");


        context.drawImage(
            camera,
            0,
            0,
            canvas.width,
            canvas.height
        );


        return canvas.toDataURL(
            "image/jpeg",
            0.85
        );

    }


    // ========================================================
    // FACE SCAN
    // ========================================================

    if (startScan) {

        startScan.addEventListener(
            "click",
            async function () {

                startScan.disabled = true;


                if (faceMessage) {

                    faceMessage.textContent =
                        "Scanning your face...";

                }


                if (cameraStatus) {

                    cameraStatus.textContent =
                        "Scanning...";

                }


                // Give the camera a moment

                await new Promise(
                    resolve =>
                        setTimeout(
                            resolve,
                            1000
                        )
                );


                try {

                    const image =
                        captureImage();


                    // ------------------------------------------------
                    // SEND IMAGE TO FLASK
                    // ------------------------------------------------

                    const response =
                        await fetch(
                            "http://127.0.0.1:5000/api/face/login",
                            {

                                method: "POST",

                                headers: {
                                    "Content-Type":
                                        "application/json"
                                },

                                body: JSON.stringify({
                                    image: image
                                })

                            }
                        );


                    const data =
                        await response.json();


                    console.log(
                        "AURA FACE LOGIN:",
                        data
                    );


                    // =================================================
                    // FACE RECOGNIZED
                    // =================================================

                    if (
                        response.ok &&
                        data.success
                    ) {

                        const user =
                            data.user;


                        // ---------------------------------------------
                        // SAVE USER INFORMATION
                        // ---------------------------------------------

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

                        if (data.token) {
                            sessionStorage.setItem(
                                "aura_token",
                                data.token
                            );
                        }


                        // ---------------------------------------------
                        // SUCCESS MESSAGE
                        // ---------------------------------------------

                        if (cameraStatus) {

                            cameraStatus.textContent =
                                "Face recognized";

                        }


                        if (faceMessage) {

                            faceMessage.textContent =
                                "Identity verified. Welcome back.";

                        }


                        console.log(
                            "AURA: Face login successful."
                        );


                        console.log(
                            "AURA: Redirecting to dashboard..."
                        );


                        // ---------------------------------------------
                        // STOP CAMERA
                        // ---------------------------------------------

                        if (stream) {

                            stream
                                .getTracks()
                                .forEach(
                                    track =>
                                        track.stop()
                                );

                        }


                        // ---------------------------------------------
                        // GO TO DASHBOARD
                        // ---------------------------------------------

                        setTimeout(
                            function () {

                                window.location.replace(
                                    "./dashboard.html"
                                );

                            },
                            500
                        );


                        return;

                    }


                    // =================================================
                    // FACE NOT RECOGNIZED
                    // =================================================

                    if (faceMessage) {

                        faceMessage.textContent =
                            data.message ||
                            "Face not recognized. Please try again.";

                    }


                    if (cameraStatus) {

                        cameraStatus.textContent =
                            "Try again";

                    }


                    startScan.disabled = false;


                } catch (error) {

                    console.error(
                        "Face login error:",
                        error
                    );


                    if (faceMessage) {

                        faceMessage.textContent =
                            "Could not connect to AURA backend.";

                    }


                    if (cameraStatus) {

                        cameraStatus.textContent =
                            "Connection error";

                    }


                    startScan.disabled = false;

                }

            }
        );

    }


    // ========================================================
    // BACK TO LOGIN
    // ========================================================

    if (backButton) {

        backButton.addEventListener(
            "click",
            function () {

                if (stream) {

                    stream
                        .getTracks()
                        .forEach(
                            track =>
                                track.stop()
                        );

                }


                window.location.href =
                    "./index.html";

            }
        );

    }


    // ========================================================
    // START
    // ========================================================

    startCamera();

});
