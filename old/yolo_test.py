from ultralytics import YOLO
import cv2
import time

# Load YOLO model
model = YOLO("yolo11n.pt")

# Open camera
camera = cv2.VideoCapture(0)

# Frame counter
frame_count = 0

# FPS timer
prev_time = time.time()

while True:

    # Read camera frame
    success, frame = camera.read()

    if not success:
        print("Could not access camera.")
        break

    frame_count += 1

    # Run YOLO tracking
    results = model.track(
        frame,
        persist=True,
        verbose=False
    )

    for result in results:

        # Get image width
        image_width = result.orig_shape[1]

        for box in result.boxes:

            # Get confidence
            confidence = float(box.conf[0])

            # Ignore low-confidence detections
            if confidence < 0.70:
                continue

            # Get class
            class_id = int(box.cls[0])
            class_name = result.names[class_id]

            # Get bounding-box coordinates
            x1, y1, x2, y2 = box.xyxy[0].tolist()

            # Calculate object center
            center_x = (x1 + x2) / 2

            # Determine direction
            if center_x < image_width / 3:
                direction = "LEFT"

            elif center_x < 2 * image_width / 3:
                direction = "CENTER"

            else:
                direction = "RIGHT"

            # Get tracking ID
            track_id = int(box.id[0]) if box.id is not None else -1

            # Print remote detections for testing
            if class_name == "remote":
                print(
                    f"Frame {frame_count}: "
                    f"REMOTE detected - {confidence:.2f}"
                )

            # Draw bounding box
            cv2.rectangle(
                frame,
                (int(x1), int(y1)),
                (int(x2), int(y2)),
                (0, 255, 0),
                2
            )

            # Create label
            label = (
                f"ID:{track_id} "
                f"{class_name} "
                f"{confidence:.2f} "
                f"{direction}"
            )

            # Draw label
            cv2.putText(
                frame,
                label,
                (int(x1), int(y1) - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

    # Calculate FPS
    current_time = time.time()

    fps = 1 / (current_time - prev_time)

    prev_time = current_time

    # Display FPS
    cv2.putText(
        frame,
        f"FPS: {fps:.1f}",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 255, 0),
        2
    )

    # Show AURA camera
    cv2.imshow("AURA - YOLO Vision", frame)

    # Press Q to quit
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

# Release camera
camera.release()

# Close OpenCV windows
cv2.destroyAllWindows()