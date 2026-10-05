import cv2

from camera.camera import Camera
from core.pipeline import AuraPipeline


def main():

    print()
    print("==========================================")
    print("AURA SYSTEM STARTING")
    print("==========================================")

    # -------------------------------------------------
    # CAMERA
    # -------------------------------------------------

    camera = Camera(
        camera_index=0
    )

    # -------------------------------------------------
    # AURA PIPELINE
    # -------------------------------------------------

    pipeline = AuraPipeline()

    # -------------------------------------------------
    # OPEN CAMERA
    # -------------------------------------------------

    try:

        camera.open()

    except RuntimeError as error:

        print(error)
        return

    # -------------------------------------------------
    # SYSTEM READY
    # -------------------------------------------------

    print()
    print("==========================================")
    print("AURA SYSTEM READY")
    print("==========================================")
    print("YOLO           : ENABLED")
    print("Tracking       : ENABLED")
    print("Depth          : ENABLED")
    print("Stable Depth   : ENABLED")
    print("Movement       : STABILIZED")
    print("Position       : ENABLED")
    print("ML Risk        : ENABLED")
    print("Event Engine   : ENABLED")
    print("==========================================")
    print()

    # -------------------------------------------------
    # MAIN LOOP
    # -------------------------------------------------

    frame_count = 0

    try:

        while True:

            success, frame = camera.read()

            if not success:

                print(
                    "ERROR: Camera frame failed."
                )

                break

            frame_count += 1

            # -------------------------------------------------
            # DEPTH EVERY 5 FRAMES
            # -------------------------------------------------

            calculate_depth = (
                frame_count % 5 == 0
            )

            # -------------------------------------------------
            # AURA PIPELINE
            # -------------------------------------------------

            objects = pipeline.process_frame(
                frame,
                calculate_depth=calculate_depth
            )

            # -------------------------------------------------
            # DRAW RESULTS
            # -------------------------------------------------

            for obj in objects:

                x1, y1, x2, y2 = obj["bbox"]

                track_id = obj["id"]

                class_name = obj["class_name"]

                movement = obj["movement"]

                position = obj["position"]

                risk = obj["risk"]

                confidence = obj[
                    "risk_confidence"
                ]

                stable_depth = obj[
                    "stable_depth"
                ]

                # ---------------------------------------------
                # BOUNDING BOX
                # ---------------------------------------------

                cv2.rectangle(

                    frame,

                    (x1, y1),

                    (x2, y2),

                    (0, 255, 0),

                    2

                )

                # ---------------------------------------------
                # OBJECT LABEL
                # ---------------------------------------------

                cv2.putText(

                    frame,

                    f"ID:{track_id} {class_name}",

                    (
                        x1,
                        max(25, y1 - 40)
                    ),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.6,

                    (0, 255, 0),

                    2

                )

                # ---------------------------------------------
                # DEPTH
                # ---------------------------------------------

                cv2.putText(

                    frame,

                    f"Depth:{stable_depth:.0f}",

                    (
                        x1,
                        max(50, y1 - 15)
                    ),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.6,

                    (0, 255, 255),

                    2

                )

                # ---------------------------------------------
                # POSITION
                # ---------------------------------------------

                cv2.putText(

                    frame,

                    position,

                    (
                        x1 + 5,
                        min(
                            y1 + 30,
                            frame.shape[0] - 65
                        )
                    ),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.7,

                    (255, 255, 0),

                    2

                )

                # ---------------------------------------------
                # MOVEMENT
                # ---------------------------------------------

                cv2.putText(

                    frame,

                    movement,

                    (
                        x1 + 5,
                        min(
                            y1 + 60,
                            frame.shape[0] - 40
                        )
                    ),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.7,

                    (0, 165, 255),

                    2

                )

                # ---------------------------------------------
                # RISK
                # ---------------------------------------------

                cv2.putText(

                    frame,

                    f"RISK: {risk} "
                    f"{confidence:.1f}%",

                    (
                        x1 + 5,
                        min(
                            y1 + 90,
                            frame.shape[0] - 10
                        )
                    ),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.7,

                    (0, 0, 255),

                    2

                )

                # ---------------------------------------------
                # EVENT
                # ---------------------------------------------

                event = obj["event"]

                if event is not None:

                    print()
                    print(
                        "=========================================="
                    )

                    print(
                        "🚨 AURA EVENT DETECTED"
                    )

                    print(
                        "=========================================="
                    )

                    print(
                        f"ID       : "
                        f"{event['track_id']}"
                    )

                    print(
                        f"Object   : "
                        f"{event['object']}"
                    )

                    print(
                        f"Position : "
                        f"{event['position']}"
                    )

                    print(
                        f"Movement : "
                        f"{event['movement']}"
                    )

                    print(
                        f"Risk     : "
                        f"{event['risk']}"
                    )

                    print(
                        f"Message  : "
                        f"{event['message']}"
                    )

                    print(
                        "=========================================="
                    )

            # -------------------------------------------------
            # AURA STATUS
            # -------------------------------------------------

            cv2.putText(

                frame,

                "AURA: ML + EVENT ENGINE",

                (20, 40),

                cv2.FONT_HERSHEY_SIMPLEX,

                0.7,

                (0, 255, 0),

                2

            )

            # -------------------------------------------------
            # FRAME COUNT
            # -------------------------------------------------

            cv2.putText(

                frame,

                f"Frame: {frame_count}",

                (20, 75),

                cv2.FONT_HERSHEY_SIMPLEX,

                0.6,

                (255, 255, 255),

                2

            )

            # -------------------------------------------------
            # SHOW CAMERA
            # -------------------------------------------------

            cv2.imshow(

                "AURA - Live AI Safety System",

                frame

            )

            # -------------------------------------------------
            # QUIT
            # -------------------------------------------------

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):

                break

    except KeyboardInterrupt:

        print()
        print(
            "AURA interrupted by user."
        )

    finally:

        camera.release()

        cv2.destroyAllWindows()

    print()
    print(
        "=========================================="
    )

    print(
        "AURA LIVE SYSTEM STOPPED"
    )

    print(
        "=========================================="
    )


if __name__ == "__main__":
    main()