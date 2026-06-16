import os
import pickle
import cv2
import numpy as np
from config import ENCODINGS_FILE, ENCODINGS_DIR
from data_manager import load_students


def get_face_descriptor(gray_face):
    """Calcule un descripteur simple basé sur les histogrammes de blocs."""
    face = cv2.resize(gray_face, (100, 100))
    blocks = []
    for r in range(0, 100, 25):
        for c in range(0, 100, 25):
            block = face[r:r+25, c:c+25]
            hist = cv2.calcHist([block], [0], None, [32], [0, 256])
            hist = cv2.normalize(hist, hist).flatten()
            blocks.append(hist)
    return np.concatenate(blocks)


def train_model(progress_callback=None, status_callback=None):
    students = load_students()
    if not students:
        raise ValueError("Aucun étudiant enregistré.")

    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

    known_descriptors = []
    known_matricules = []
    total = len(students)

    for idx, student in enumerate(students):
        matricule = student["matricule"]
        nom = student["nom"]
        prenom = student["prenom"]

        if status_callback:
            status_callback(f"Encodage {prenom} {nom} ({idx+1}/{total}) - Appuyez ESPACE")

        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(0)

        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        for _ in range(5):
            cap.read()

        collected = []
        target = 20
        window = f"Encodage - {prenom} {nom} | ESPACE=capturer | Q=suivant"

        while len(collected) < target:
            ret, frame = cap.read()
            if not ret or frame is None:
                continue

            display = frame.copy()
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.equalizeHist(gray)

            faces = face_cascade.detectMultiScale(gray, 1.1, 3, minSize=(60, 60))

            if len(faces) > 0:
                x, y, w, h = faces[0]
                cv2.rectangle(display, (x, y), (x+w, y+h), (0, 255, 0), 2)
                msg = f"Visage detecte - ESPACE ({len(collected)}/{target})"
                color = (0, 255, 0)
            else:
                msg = "Pas de visage - rapprochez-vous"
                color = (0, 0, 255)

            overlay = display.copy()
            cv2.rectangle(overlay, (0, 0), (640, 50), (0, 0, 0), -1)
            cv2.addWeighted(overlay, 0.6, display, 0.4, 0, display)
            cv2.putText(display, msg, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            cv2.putText(display, f"{prenom} {nom}", (10, 460),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)

            cv2.imshow(window, display)
            key = cv2.waitKey(1) & 0xFF

            if key == ord(' ') and len(faces) > 0:
                x, y, w, h = faces[0]
                face_roi = gray[y:y+h, x:x+w]
                desc = get_face_descriptor(face_roi)
                collected.append(desc)
                flash = display.copy()
                cv2.rectangle(flash, (0, 0), (640, 480), (0, 255, 0), 10)
                cv2.imshow(window, flash)
                cv2.waitKey(150)

            elif key == ord('q') or key == 27:
                break

        cap.release()
        cv2.destroyAllWindows()

        if collected:
            mean_desc = np.mean(collected, axis=0)
            known_descriptors.append(mean_desc)
            known_matricules.append(matricule)

        if progress_callback:
            progress_callback(idx + 1, total)

    if not known_descriptors:
        raise ValueError("Aucun visage capturé. Recommencez.")

    os.makedirs(ENCODINGS_DIR, exist_ok=True)
    with open(ENCODINGS_FILE, "wb") as f:
        pickle.dump({"descriptors": known_descriptors, "matricules": known_matricules}, f)

    return len(known_descriptors), 0, len(known_descriptors)


def load_encodings():
    if not os.path.exists(ENCODINGS_FILE):
        raise FileNotFoundError("Modèle introuvable. Veuillez entraîner le modèle.")
    with open(ENCODINGS_FILE, "rb") as f:
        data = pickle.load(f)
    return data["descriptors"], data["matricules"]
