import cv2
import time
import numpy as np
from collections import defaultdict
from datetime import datetime
from config import VERIFICATION_DURATION
from train_faces import load_encodings, get_face_descriptor
from data_manager import load_students


def verify_attendance(progress_callback=None, status_callback=None):
    known_descriptors, known_matricules = load_encodings()
    students = load_students()

    if not students:
        raise ValueError("Aucun étudiant enregistré.")

    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Impossible d'accéder à la webcam.")

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    for _ in range(5):
        cap.read()

    detection_counts = defaultdict(int)
    start_time = time.time()
    window = "Verification des presences"

    try:
        while True:
            elapsed = time.time() - start_time
            remaining = max(0, VERIFICATION_DURATION - elapsed)
            if elapsed >= VERIFICATION_DURATION:
                break

            ret, frame = cap.read()
            if not ret or frame is None:
                continue

            display = frame.copy()
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.equalizeHist(gray)

            faces = face_cascade.detectMultiScale(gray, 1.1, 3, minSize=(60, 60))

            for (x, y, w, h) in faces:
                face_roi = gray[y:y+h, x:x+w]
                desc = get_face_descriptor(face_roi)

                # Comparer avec tous les descripteurs connus
                distances = [np.linalg.norm(desc - d) for d in known_descriptors]
                best_idx = int(np.argmin(distances))
                best_dist = distances[best_idx]

                if best_dist < 3.0:
                    matricule = known_matricules[best_idx]
                    detection_counts[matricule] += 1
                    name = matricule
                    color = (0, 200, 0)
                else:
                    name = "Inconnu"
                    color = (0, 0, 255)

                cv2.rectangle(display, (x, y), (x+w, y+h), color, 2)
                cv2.rectangle(display, (x, y+h-25), (x+w, y+h), color, -1)
                cv2.putText(display, name, (x+4, y+h-6),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)

            overlay = display.copy()
            cv2.rectangle(overlay, (0, 0), (640, 45), (0, 0, 0), -1)
            cv2.addWeighted(overlay, 0.6, display, 0.4, 0, display)
            cv2.putText(display, f"Temps: {remaining:.1f}s", (10, 28),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

            if progress_callback:
                progress_callback(elapsed, VERIFICATION_DURATION)
            if status_callback:
                status_callback(f"Vérification... {remaining:.1f}s")

            cv2.imshow(window, display)
            if cv2.waitKey(1) & 0xFF == 27:
                break

    finally:
        cap.release()
        cv2.destroyAllWindows()

    confirmed = {m for m, c in detection_counts.items() if c >= 3}

    results = []
    for student in students:
        mat = student["matricule"]
        results.append({
            "matricule": mat,
            "nom": student["nom"],
            "prenom": student["prenom"],
            "statut": "Présent" if mat in confirmed else "Absent",
            "date": datetime.now().strftime("%Y-%m-%d"),
            "heure": datetime.now().strftime("%H:%M:%S"),
        })

    return results
