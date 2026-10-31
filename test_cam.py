import time

import cv2

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FPS, 60)
n, t0 = 0, time.perf_counter()
while True:
    ok, img = cap.read()
    if not ok:
        break
    n += 1
    if n % 120 == 0:
        print(f"{n / (time.perf_counter() - t0):.1f} fps")
    cv2.imshow("cam", img)
    if cv2.waitKey(1) == 27:
        break
cap.release()
