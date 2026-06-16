import json
import os
from datetime import datetime
from config import STUDENTS_JSON, DATA_DIR


def load_students():
    if not os.path.exists(STUDENTS_JSON):
        return []
    try:
        with open(STUDENTS_JSON, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []


def save_students(students):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(STUDENTS_JSON, "w", encoding="utf-8") as f:
        json.dump(students, f, ensure_ascii=False, indent=4)


def add_student(matricule, nom, prenom):
    students = load_students()
    for s in students:
        if s["matricule"] == matricule:
            raise ValueError(f"Le matricule {matricule} existe déjà.")
    student = {
        "matricule": matricule,
        "nom": nom,
        "prenom": prenom,
        "date_ajout": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    students.append(student)
    save_students(students)
    return student


def get_student_by_matricule(matricule):
    students = load_students()
    for s in students:
        if s["matricule"] == matricule:
            return s
    return None


def delete_student(matricule):
    students = load_students()
    students = [s for s in students if s["matricule"] != matricule]
    save_students(students)


def get_all_matricules():
    return [s["matricule"] for s in load_students()]
