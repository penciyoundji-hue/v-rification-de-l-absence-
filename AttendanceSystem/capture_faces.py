import cv2
import os
import time
import numpy as np
from config import DATASET_DIR, IMAGES_PER_STUDENT


def capture_student_faces(matricule, nom, prenom, progress_callback=None, status_callback=None):
    folder_name = f"{matricule}_{nom}_{prenom}"
    save_dir = os.path.join(DATASET_DIR, folder_name)
    os.makedirs(save_dir, exist_ok=True)

    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Impossible d'accéder à la webcam.")

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 30)

    count = 0
    total = IMAGES_PER_STUDENT
    window_name = f"Capture - {prenom} {nom} | ESPACE=capturer  Q=quitter"

    if status_callback:
        status_callback("Appuyez sur ESPACE pour capturer une photo")

    try:
        while count < total:
            ret, frame = cap.read()
            if not ret or frame is None:
                time.sleep(0.03)
                continue

            display = frame.copy()
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(80, 80))

            if len(faces) == 0:
                msg = "Aucun visage detecte"
                color = (0, 0, 255)
            elif len(faces) > 1:
                msg = "Plusieurs visages - restez seul"
                color = (0, 165, 255)
            else:
                x, y, w, h = faces[0]
                cv2.rectangle(display, (x, y), (x+w, y+h), (0, 255, 0), 2)
                msg = f"Visage detecte - ESPACE pour capturer ({count}/{total})"
                color = (0, 255, 0)

            overlay = display.copy()
            cv2.rectangle(overlay, (0, 0), (640, 50), (0, 0, 0), -1)
            cv2.addWeighted(overlay, 0.6, display, 0.4, 0, display)
            cv2.putText(display, msg, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            cv2.putText(display, f"Photos: {count}/{total}", (10, 460),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

            cv2.imshow(window_name, display)
            key = cv2.waitKey(1) & 0xFF

            if key == ord(' '):  # ESPACE
                if len(faces) == 1:
                    img_path = os.path.join(save_dir, f"{count:04d}.jpg")
                    cv2.imwrite(img_path, frame)
                    count += 1
                    if progress_callback:
                        progress_callback(count, total)
                    if status_callback:
                        status_callback(f"{count}/{total} photos capturees")
                    # Flash vert pour confirmer
                    flash = display.copy()
                    cv2.rectangle(flash, (0, 0), (640, 480), (0, 255, 0), 8)
                    cv2.imshow(window_name, flash)
                    cv2.waitKey(100)
                else:
                    if status_callback:
                        status_callback("Positionnez-vous face a la camera")

            elif key == ord('q') or key == 27:
                raise InterruptedError("Capture annulee.")

    finally:
        cap.release()
        cv2.destroyAllWindows()

    if count < 5:
        raise ValueError(f"Seulement {count} photos. Minimum requis: 5.")

    return count, save_dir
