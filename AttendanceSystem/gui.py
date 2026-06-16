import customtkinter as ctk
from tkinter import messagebox, ttk
import tkinter as tk
import threading
import os
from datetime import datetime

from config import COLORS, STUDENTS_JSON, ENCODINGS_FILE
from data_manager import load_students, add_student, delete_student
from capture_faces import capture_student_faces
from train_faces import train_model
from attendance import verify_attendance
from export import export_excel, export_csv

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class AttendanceApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Système de Gestion des Présences")
        self.geometry("1200x720")
        self.minsize(1000, 600)
        self.configure(fg_color=COLORS["bg_main"])

        self.current_attendance = []
        self.active_page = None

        self._build_layout()
        self._show_dashboard()

    # ─── Layout ────────────────────────────────────────────────
    def _build_layout(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(self, fg_color=COLORS["sidebar"], width=220, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        self.content = ctk.CTkFrame(self, fg_color=COLORS["bg_main"], corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self._build_sidebar()

    def _build_sidebar(self):
        title_frame = ctk.CTkFrame(self.sidebar, fg_color="#1A252F", corner_radius=0, height=70)
        title_frame.pack(fill="x")
        title_frame.pack_propagate(False)

        ctk.CTkLabel(
            title_frame, text="🎓 FaceAttend",
            font=ctk.CTkFont(family="Helvetica", size=18, weight="bold"),
            text_color=COLORS["white"]
        ).place(relx=0.5, rely=0.5, anchor="center")

        nav_items = [
            ("🏠  Tableau de bord", "dashboard"),
            ("👤  Ajouter étudiant", "add_student"),
            ("🎥  Capture visage", "capture"),
            ("🧠  Entraîner modèle", "train"),
            ("✅  Vérifier présences", "verify"),
            ("📋  Historique", "history"),
            ("📊  Export Excel", "excel"),
            ("📄  Export CSV", "csv"),
        ]

        self.nav_buttons = {}
        nav_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        nav_frame.pack(fill="both", expand=True, pady=(10, 0))

        for label, key in nav_items:
            btn = ctk.CTkButton(
                nav_frame,
                text=label,
                anchor="w",
                font=ctk.CTkFont(size=13),
                fg_color="transparent",
                text_color=COLORS["white"],
                hover_color=COLORS["sidebar_hover"],
                corner_radius=0,
                height=44,
                command=lambda k=key: self._nav(k),
            )
            btn.pack(fill="x", padx=0, pady=1)
            self.nav_buttons[key] = btn

        ver_label = ctk.CTkLabel(
            self.sidebar, text="v1.0  •  Python 3.11",
            font=ctk.CTkFont(size=10), text_color="#7F8C8D"
        )
        ver_label.pack(side="bottom", pady=10)

    def _nav(self, key):
        for k, btn in self.nav_buttons.items():
            btn.configure(fg_color=COLORS["sidebar_active"] if k == key else "transparent")
        actions = {
            "dashboard": self._show_dashboard,
            "add_student": self._show_add_student,
            "capture": self._show_capture,
            "train": self._show_train,
            "verify": self._show_verify,
            "history": self._show_history,
            "excel": self._do_export_excel,
            "csv": self._do_export_csv,
        }
        if key in actions:
            if key not in ("excel", "csv"):
                self.active_page = key
            actions[key]()

    def _clear_content(self):
        for w in self.content.winfo_children():
            w.destroy()

    def _page_title(self, title, subtitle=""):
        header = ctk.CTkFrame(self.content, fg_color=COLORS["white"], corner_radius=12, height=80)
        header.pack(fill="x", padx=20, pady=(20, 0))
        header.pack_propagate(False)

        ctk.CTkLabel(header, text=title,
                     font=ctk.CTkFont(size=20, weight="bold"),
                     text_color=COLORS["text_main"]).pack(anchor="w", padx=20, pady=(18, 0))
        if subtitle:
            ctk.CTkLabel(header, text=subtitle,
                         font=ctk.CTkFont(size=12),
                         text_color=COLORS["text_secondary"]).pack(anchor="w", padx=20)

    def _card(self, parent, **kwargs):
        return ctk.CTkFrame(parent, fg_color=COLORS["white"], corner_radius=12, **kwargs)

    def _btn(self, parent, text, command, color=None, **kwargs):
        return ctk.CTkButton(
            parent, text=text, command=command,
            fg_color=color or COLORS["button"],
            hover_color=COLORS["button_hover"],
            corner_radius=8, height=38,
            font=ctk.CTkFont(size=13, weight="bold"),
            **kwargs
        )

    # ─── Dashboard ─────────────────────────────────────────────
    def _show_dashboard(self):
        self._clear_content()
        self._page_title("Tableau de bord", "Vue d'ensemble du système")

        students = load_students()
        has_enc = os.path.exists(ENCODINGS_FILE)

        stats = ctk.CTkFrame(self.content, fg_color="transparent")
        stats.pack(fill="x", padx=20, pady=16)

        items = [
            ("👥", str(len(students)), "Étudiants enregistrés", COLORS["button"]),
            ("🧠", "Prêt" if has_enc else "Non entraîné", "Modèle IA", COLORS["present"] if has_enc else COLORS["absent"]),
            ("✅", str(sum(1 for r in self.current_attendance if r["statut"] == "Présent")), "Présents (dernière session)", COLORS["present"]),
            ("❌", str(sum(1 for r in self.current_attendance if r["statut"] == "Absent")), "Absents (dernière session)", COLORS["absent"]),
        ]

        for i, (icon, value, label, color) in enumerate(items):
            stats.grid_columnconfigure(i, weight=1)
            card = self._card(stats, height=110)
            card.grid(row=0, column=i, padx=8, sticky="ew")
            card.grid_propagate(False)

            ctk.CTkLabel(card, text=icon, font=ctk.CTkFont(size=26)).place(x=16, y=16)
            ctk.CTkLabel(card, text=value,
                         font=ctk.CTkFont(size=26, weight="bold"),
                         text_color=color).place(x=16, y=46)
            ctk.CTkLabel(card, text=label,
                         font=ctk.CTkFont(size=11),
                         text_color=COLORS["text_secondary"]).place(x=16, y=80)

        info = self._card(self.content)
        info.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        ctk.CTkLabel(info, text="Démarrage rapide",
                     font=ctk.CTkFont(size=15, weight="bold"),
                     text_color=COLORS["text_main"]).pack(anchor="w", padx=20, pady=(16, 8))

        steps = [
            "1️⃣   Ajoutez les étudiants via 'Ajouter étudiant'",
            "2️⃣   Capturez les visages via 'Capture visage'",
            "3️⃣   Entraînez le modèle via 'Entraîner modèle'",
            "4️⃣   Lancez la vérification via 'Vérifier présences'",
            "5️⃣   Exportez les résultats en Excel ou CSV",
        ]
        for step in steps:
            ctk.CTkLabel(info, text=step,
                         font=ctk.CTkFont(size=13),
                         text_color=COLORS["text_main"]).pack(anchor="w", padx=24, pady=3)

    # ─── Add Student ───────────────────────────────────────────
    def _show_add_student(self):
        self._clear_content()
        self._page_title("Ajouter un étudiant", "Enregistrez un nouvel étudiant dans le système")

        form_card = self._card(self.content)
        form_card.pack(padx=20, pady=16, fill="x")

        fields = [("Matricule *", "ex: 2025001"), ("Nom *", "ex: Benali"), ("Prénom *", "ex: Sara")]
        self._student_vars = {}

        for i, (label, placeholder) in enumerate(fields):
            ctk.CTkLabel(form_card, text=label,
                         font=ctk.CTkFont(size=13, weight="bold"),
                         text_color=COLORS["text_main"]).grid(row=i, column=0, padx=20, pady=(14, 2), sticky="w")
            var = ctk.StringVar()
            entry = ctk.CTkEntry(form_card, textvariable=var, placeholder_text=placeholder,
                                 width=320, height=38, corner_radius=8)
            entry.grid(row=i, column=1, padx=20, pady=(14, 2), sticky="w")
            key = label.replace(" *", "").lower()
            self._student_vars[key] = var

        btn_frame = ctk.CTkFrame(form_card, fg_color="transparent")
        btn_frame.grid(row=len(fields), column=0, columnspan=2, padx=20, pady=16, sticky="w")
        self._btn(btn_frame, "💾  Enregistrer l'étudiant", self._save_student).pack(side="left", padx=(0, 10))
        self._btn(btn_frame, "🔄  Réinitialiser", self._reset_student_form, color="#95A5A6").pack(side="left")

        list_card = self._card(self.content)
        list_card.pack(padx=20, pady=(0, 20), fill="both", expand=True)

        ctk.CTkLabel(list_card, text="Étudiants enregistrés",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=COLORS["text_main"]).pack(anchor="w", padx=20, pady=(14, 6))

        self._render_student_table(list_card)

    def _render_student_table(self, parent):
        for w in parent.winfo_children():
            if isinstance(w, ttk.Treeview) or isinstance(w, tk.Frame) or str(w).endswith("frame"):
                w.destroy()

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Custom.Treeview",
                         background=COLORS["white"],
                         foreground=COLORS["text_main"],
                         rowheight=30,
                         fieldbackground=COLORS["white"],
                         font=("Helvetica", 11))
        style.configure("Custom.Treeview.Heading",
                         background=COLORS["sidebar"],
                         foreground=COLORS["white"],
                         font=("Helvetica", 11, "bold"))
        style.map("Custom.Treeview", background=[("selected", COLORS["button"])])

        cols = ("Matricule", "Nom", "Prénom", "Date d'ajout")
        tree_frame = tk.Frame(parent, bg=COLORS["white"])
        tree_frame.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        tree = ttk.Treeview(tree_frame, columns=cols, show="headings", style="Custom.Treeview")
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=180, anchor="center")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        students = load_students()
        for s in students:
            tree.insert("", "end", values=(s["matricule"], s["nom"], s["prenom"], s.get("date_ajout", "")))

        self._student_tree = tree

        del_frame = ctk.CTkFrame(parent, fg_color="transparent")
        del_frame.pack(anchor="e", padx=16, pady=(0, 10))
        self._btn(del_frame, "🗑  Supprimer sélectionné", self._delete_selected_student, color=COLORS["absent"]).pack()

    def _save_student(self):
        mat = self._student_vars["matricule"].get().strip()
        nom = self._student_vars["nom"].get().strip()
        prenom = self._student_vars["prénom"].get().strip()

        if not mat or not nom or not prenom:
            messagebox.showerror("Champs manquants", "Veuillez remplir tous les champs obligatoires.")
            return
        try:
            add_student(mat, nom, prenom)
            messagebox.showinfo("Succès", f"Étudiant {prenom} {nom} ajouté avec succès.")
            self._reset_student_form()
            self._show_add_student()
        except ValueError as e:
            messagebox.showerror("Erreur", str(e))

    def _reset_student_form(self):
        for var in self._student_vars.values():
            var.set("")

    def _delete_selected_student(self):
        if not hasattr(self, "_student_tree"):
            return
        selected = self._student_tree.selection()
        if not selected:
            messagebox.showwarning("Aucune sélection", "Veuillez sélectionner un étudiant à supprimer.")
            return
        values = self._student_tree.item(selected[0])["values"]
        mat = str(values[0])
        if messagebox.askyesno("Confirmation", f"Supprimer l'étudiant {values[2]} {values[1]} ?"):
            delete_student(mat)
            self._show_add_student()

    # ─── Capture ───────────────────────────────────────────────
    def _show_capture(self):
        self._clear_content()
        self._page_title("Capture de visage", "Capturez les images faciales d'un étudiant")

        card = self._card(self.content)
        card.pack(padx=20, pady=16, fill="x")

        students = load_students()
        if not students:
            ctk.CTkLabel(card, text="⚠️  Aucun étudiant enregistré. Ajoutez d'abord un étudiant.",
                         font=ctk.CTkFont(size=13), text_color=COLORS["absent"]).pack(padx=20, pady=20)
            return

        ctk.CTkLabel(card, text="Sélectionnez un étudiant :",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=COLORS["text_main"]).pack(anchor="w", padx=20, pady=(16, 4))

        options = [f"{s['matricule']} — {s['prenom']} {s['nom']}" for s in students]
        self._capture_var = ctk.StringVar(value=options[0])
        ctk.CTkOptionMenu(card, variable=self._capture_var, values=options,
                          width=380, height=38, corner_radius=8).pack(anchor="w", padx=20, pady=(0, 14))

        self._capture_progress = ctk.CTkProgressBar(card, width=400, height=14, corner_radius=7)
        self._capture_progress.pack(anchor="w", padx=20, pady=(0, 4))
        self._capture_progress.set(0)

        self._capture_status = ctk.CTkLabel(card, text="En attente...",
                                             font=ctk.CTkFont(size=12),
                                             text_color=COLORS["text_secondary"])
        self._capture_status.pack(anchor="w", padx=20, pady=(0, 14))

        self._btn(card, "🎥  Démarrer la capture", self._start_capture).pack(anchor="w", padx=20, pady=(0, 16))

    def _start_capture(self):
        sel = self._capture_var.get()
        matricule = sel.split(" — ")[0]
        students = load_students()
        student = next((s for s in students if s["matricule"] == matricule), None)
        if not student:
            messagebox.showerror("Erreur", "Étudiant introuvable.")
            return

        def run():
            try:
                def on_progress(current, total):
                    self._capture_progress.set(current / total)
                    self._capture_status.configure(text=f"{current}/{total} images capturées")

                def on_status(msg):
                    self._capture_status.configure(text=msg)

                count, folder = capture_student_faces(
                    student["matricule"], student["nom"], student["prenom"],
                    progress_callback=on_progress, status_callback=on_status
                )
                self.after(0, lambda: messagebox.showinfo("Succès", f"{count} images capturées.\nDossier: {folder}"))
                self.after(0, lambda: self._capture_status.configure(text=f"✅ {count} images capturées avec succès"))
            except InterruptedError:
                self.after(0, lambda: self._capture_status.configure(text="Capture annulée."))
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Erreur", str(e)))
                self.after(0, lambda: self._capture_status.configure(text=f"Erreur: {e}"))

        threading.Thread(target=run, daemon=True).start()

    # ─── Train ─────────────────────────────────────────────────
    def _show_train(self):
        self._clear_content()
        self._page_title("Entraîner le modèle", "Générez les encodages faciaux depuis le dataset")

        card = self._card(self.content)
        card.pack(padx=20, pady=16, fill="x")

        self._train_progress = ctk.CTkProgressBar(card, width=500, height=14, corner_radius=7)
        self._train_progress.pack(padx=20, pady=(20, 6))
        self._train_progress.set(0)

        self._train_status = ctk.CTkLabel(card, text="Prêt à entraîner.",
                                           font=ctk.CTkFont(size=12),
                                           text_color=COLORS["text_secondary"])
        self._train_status.pack(padx=20, pady=(0, 16))

        self._btn(card, "🧠  Lancer l'entraînement", self._start_train).pack(padx=20, pady=(0, 20))

    def _start_train(self):
        def run():
            try:
                def on_progress(current, total):
                    self._train_progress.set(current / total)
                def on_status(msg):
                    self._train_status.configure(text=msg)

                processed, errors, total_enc = train_model(on_progress, on_status)
                msg = f"✅ Entraînement terminé!\n{processed} images traitées\n{total_enc} encodages générés\n{errors} images ignorées"
                self.after(0, lambda: messagebox.showinfo("Entraînement terminé", msg))
                self.after(0, lambda: self._train_status.configure(text=f"✅ {total_enc} encodages générés."))
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Erreur", str(e)))
                self.after(0, lambda: self._train_status.configure(text=f"Erreur: {e}"))

        self._train_status.configure(text="Entraînement en cours...")
        self._train_progress.set(0)
        threading.Thread(target=run, daemon=True).start()

    # ─── Verify ────────────────────────────────────────────────
    def _show_verify(self):
        self._clear_content()
        self._page_title("Vérification des présences", "Détectez automatiquement les étudiants présents")

        card = self._card(self.content)
        card.pack(padx=20, pady=16, fill="x")

        self._verify_status = ctk.CTkLabel(card, text="Placez tous les étudiants face à la caméra, puis cliquez sur Démarrer.",
                                            font=ctk.CTkFont(size=13),
                                            text_color=COLORS["text_secondary"],
                                            wraplength=700)
        self._verify_status.pack(padx=20, pady=(18, 10))

        self._verify_progress = ctk.CTkProgressBar(card, width=500, height=12, corner_radius=7)
        self._verify_progress.pack(padx=20, pady=(0, 8))
        self._verify_progress.set(0)

        self._btn(card, "✅  Démarrer la vérification", self._start_verify).pack(padx=20, pady=(0, 20))

        self._result_card = self._card(self.content)
        self._result_card.pack(padx=20, pady=(0, 20), fill="both", expand=True)

        if self.current_attendance:
            self._render_attendance_table(self._result_card)

    def _start_verify(self):
        self._verify_status.configure(text="⏳ Vérification en cours...")
        self._verify_progress.set(0)

        def run():
            try:
                from config import VERIFICATION_DURATION

                def on_progress(elapsed, total):
                    self._verify_progress.set(elapsed / total)

                def on_status(msg):
                    self._verify_status.configure(text=msg)

                results = verify_attendance(on_progress, on_status)
                self.current_attendance = results
                self.after(0, self._after_verify)
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Erreur", str(e)))
                self.after(0, lambda: self._verify_status.configure(text=f"Erreur: {e}"))

        threading.Thread(target=run, daemon=True).start()

    def _after_verify(self):
        self._verify_status.configure(text="✅ Vérification terminée.")
        self._verify_progress.set(1)
        for w in self._result_card.winfo_children():
            w.destroy()
        self._render_attendance_table(self._result_card)

    def _render_attendance_table(self, parent):
        results = self.current_attendance
        if not results:
            ctk.CTkLabel(parent, text="Aucune donnée de présence.",
                         font=ctk.CTkFont(size=13),
                         text_color=COLORS["text_secondary"]).pack(pady=20)
            return

        total = len(results)
        presents = sum(1 for r in results if r["statut"] == "Présent")
        absents = total - presents

        summary = ctk.CTkFrame(parent, fg_color="transparent")
        summary.pack(fill="x", padx=16, pady=(14, 6))

        for text, color in [
            (f"Total: {total}", COLORS["text_main"]),
            (f"✅ Présents: {presents}", COLORS["present"]),
            (f"❌ Absents: {absents}", COLORS["absent"]),
        ]:
            ctk.CTkLabel(summary, text=text,
                         font=ctk.CTkFont(size=13, weight="bold"),
                         text_color=color).pack(side="left", padx=16)

        style = ttk.Style()
        style.configure("Att.Treeview", rowheight=28, font=("Helvetica", 11))
        style.configure("Att.Treeview.Heading", font=("Helvetica", 11, "bold"),
                         background=COLORS["sidebar"], foreground=COLORS["white"])

        cols = ("Matricule", "Nom", "Prénom", "Statut")
        tree_frame = tk.Frame(parent, bg=COLORS["white"])
        tree_frame.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        tree = ttk.Treeview(tree_frame, columns=cols, show="headings", style="Att.Treeview")
        widths = [130, 160, 160, 120]
        for col, w in zip(cols, widths):
            tree.heading(col, text=col)
            tree.column(col, width=w, anchor="center")

        tree.tag_configure("present", background="#D5F5E3", foreground="#1E8449")
        tree.tag_configure("absent", background="#FADBD8", foreground="#C0392B")

        sb = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        for r in results:
            tag = "present" if r["statut"] == "Présent" else "absent"
            tree.insert("", "end",
                        values=(r["matricule"], r["nom"], r["prenom"], r["statut"]),
                        tags=(tag,))

    # ─── History ───────────────────────────────────────────────
    def _show_history(self):
        self._clear_content()
        self._page_title("Historique", "Rapports de présence exportés")

        card = self._card(self.content)
        card.pack(padx=20, pady=16, fill="both", expand=True)

        from config import REPORTS_DIR
        files = []
        if os.path.exists(REPORTS_DIR):
            files = sorted(os.listdir(REPORTS_DIR), reverse=True)

        if not files:
            ctk.CTkLabel(card, text="Aucun rapport exporté pour l'instant.",
                         font=ctk.CTkFont(size=13),
                         text_color=COLORS["text_secondary"]).pack(pady=30)
            return

        for fname in files:
            row = ctk.CTkFrame(card, fg_color=COLORS["bg_main"], corner_radius=8, height=42)
            row.pack(fill="x", padx=16, pady=4)
            row.pack_propagate(False)
            icon = "📊" if fname.endswith(".xlsx") else "📄"
            ctk.CTkLabel(row, text=f"{icon}  {fname}",
                         font=ctk.CTkFont(size=12),
                         text_color=COLORS["text_main"]).pack(side="left", padx=12, pady=8)
            size = os.path.getsize(os.path.join(REPORTS_DIR, fname))
            ctk.CTkLabel(row, text=f"{size // 1024 + 1} KB",
                         font=ctk.CTkFont(size=11),
                         text_color=COLORS["text_secondary"]).pack(side="right", padx=12)

    # ─── Export ────────────────────────────────────────────────
    def _do_export_excel(self):
        if not self.current_attendance:
            messagebox.showwarning("Aucune donnée", "Effectuez d'abord une vérification des présences.")
            return
        try:
            path = export_excel(self.current_attendance)
            messagebox.showinfo("Export réussi", f"Fichier Excel créé :\n{path}")
        except Exception as e:
            messagebox.showerror("Erreur d'export", str(e))

    def _do_export_csv(self):
        if not self.current_attendance:
            messagebox.showwarning("Aucune donnée", "Effectuez d'abord une vérification des présences.")
            return
        try:
            path = export_csv(self.current_attendance)
            messagebox.showinfo("Export réussi", f"Fichier CSV créé :\n{path}")
        except Exception as e:
            messagebox.showerror("Erreur d'export", str(e))
