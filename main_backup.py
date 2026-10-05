import cv2
import numpy as np

camera = cv2.VideoCapture(0)

while True:
    success, frame = camera.read()
    print("Data type:", frame.dtype)
    print("Dimensions:", frame.ndim)
    print("Shape:", frame.shape)


    if not success:
        print("Could not access the camera.")
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 100, 200)

    cv2.namedWindow("AAAA COLOR")
    cv2.namedWindow("BBBB GRAY")
    cv2.namedWindow("CCCC EDGES")

    cv2.moveWindow("AAAA COLOR", 50, 50)
    cv2.moveWindow("BBBB GRAY", 700, 50)
    cv2.moveWindow("CCCC EDGES", 700, 300)

    cv2.imshow("AAAA COLOR", frame)
    cv2.imshow("BBBB GRAY", gray)
    cv2.imshow("CCCC EDGES", edges)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()