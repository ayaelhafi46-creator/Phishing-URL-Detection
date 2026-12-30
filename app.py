import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import joblib
import pandas as pd

from explication import rapport
from features import features, hote
from lot import SEUIL, analyser_urls, lire_urls

paquet = joblib.load("modele.joblib")
modele = paquet["modele"]
mediane = paquet["mediane"]

VERT, ROUGE, GRIS, BLEU = "green", "red", "gray", "#1565C0"
LARGEUR_BARRE = 500
MAX_LOT = 50000

derniere = {}      # dernière analyse (pour copier / exporter)
historique = []    # URLs analysées pendant la session (la plus récente en premier)
lot = {"df": None}  # résultat de la dernière analyse par lot


# ---------- Utilitaires ----------
def message(texte):
    """Petit message temporaire sous les boutons."""
    statut.config(text=texte)
    fen.after(3000, lambda: statut.config(text=""))


def texte_complet():
    return f"URL : {derniere['url']}\n{derniere['resultat']}\n\n{derniere['rapport']}"


def afficher_barre(p):
    barre.delete("all")
    x = LARGEUR_BARRE * p
    barre.create_rectangle(0, 0, x, 22, fill=ROUGE, width=0)
    barre.create_rectangle(x, 0, LARGEUR_BARRE, 22, fill=VERT, width=0)
    legende.config(text=f"Phishing : {p:.1%}     Légitime : {1 - p:.1%}")


def reinitialiser(texte="", couleur="black"):
    resultat.config(text=texte, fg=couleur)
    barre.delete("all")
    legende.config(text="")
    zone.pack_forget()
    derniere.clear()


# ---------- Analyse d'une URL ----------
def analyser(event=None, memoriser=True):
    url = champ.get().strip()
    if "." not in hote(url):
        reinitialiser("URL invalide")
        return
    f = features(url)
    p = modele.predict_proba(pd.DataFrame([f]))[0][0]  # probabilité de phishing
    if p >= SEUIL:
        msg, etiquette, couleur = f"ALERTE : phishing probable ({p:.1%})", "Phishing", ROUGE
    else:
        msg, etiquette, couleur = f"Probablement légitime ({1 - p:.1%})", "Légitime", VERT
    resultat.config(text=msg, fg=couleur)
    afficher_barre(p)

    texte = rapport(f, p, modele, mediane)
    details.config(text="\n".join(f"{k} : {round(v, 3)}" for k, v in f.items()))
    texte_rapport.config(text=texte)
    zone.pack(pady=8, before=actions)
    derniere.update(url=url, resultat=msg, rapport=texte, features=f)

    if memoriser:
        historique.insert(0, url)
        liste.insert(0, f"{etiquette} ({max(p, 1 - p):.0%})  -  {url}")
        liste.itemconfig(0, fg=couleur)
        if len(historique) > 50:
            historique.pop()
            liste.delete(tk.END)


def effacer():
    champ.delete(0, tk.END)
    reinitialiser()
    champ.focus_set()


def coller():
    try:
        texte = fen.clipboard_get()
    except tk.TclError:
        messagebox.showinfo("Presse-papiers", "Le presse-papiers est vide.")
        return
    champ.delete(0, tk.END)
    champ.insert(0, texte.strip())
    champ.focus_set()


def copier_resultat():
    if not derniere:
        messagebox.showinfo("Information", "Analysez d'abord une URL.")
        return
    fen.clipboard_clear()
    fen.clipboard_append(texte_complet())
    message("Résultat copié.")


def exporter_rapport():
    if not derniere:
        messagebox.showinfo("Information", "Analysez d'abord une URL.")
        return
    chemin = filedialog.asksaveasfilename(
        defaultextension=".txt", initialfile="rapport_analyse.txt",
        filetypes=[("Fichier texte", "*.txt")])
    if not chemin:
        return
    carac = "\n".join(f"{k} : {round(v, 3)}" for k, v in derniere["features"].items())
    with open(chemin, "w", encoding="utf-8") as fichier:
        fichier.write(texte_complet() + "\n\nCaractéristiques :\n" + carac + "\n")
    message("Rapport enregistré.")


def rejouer(event=None):
    selection = liste.curselection()
    if selection:
        champ.delete(0, tk.END)
        champ.insert(0, historique[selection[0]])
        analyser(memoriser=False)


# ---------- Analyse par lot ----------
def analyser_lot(urls):
    lot["df"] = analyser_urls(urls, modele)
    tableau.delete(*tableau.get_children())
    for url, res, p in lot["df"].itertuples(index=False):
        tag = "phishing" if res.startswith("Phishing") else "legitime" if res.startswith("Prob") else "invalide"
        tableau.insert("", tk.END, values=(url, res, "" if pd.isna(p) else f"{p:.1%}"), tags=(tag,))
    n = lot["df"]["Résultat"].value_counts()
    resume.config(text=(f"{len(urls)} URL analysées : {n.get('Phishing probable', 0)} phishing probable, "
                        f"{n.get('Probablement légitime', 0)} probablement légitimes, "
                        f"{n.get('URL invalide', 0)} invalides."))


def choisir_fichier():
    chemin = filedialog.askopenfilename(
        filetypes=[("Fichiers texte ou CSV", "*.txt *.csv"), ("Tous les fichiers", "*.*")])
    if not chemin:
        return
    try:
        urls = lire_urls(chemin)
    except Exception as erreur:
        messagebox.showerror("Erreur", f"Impossible de lire le fichier : {erreur}")
        return
    if not urls:
        messagebox.showinfo("Information", "Aucune URL trouvée dans ce fichier.")
        return
    if len(urls) > MAX_LOT:
        urls = urls[:MAX_LOT]
        messagebox.showinfo("Information", f"Seules les {MAX_LOT} premières URL sont analysées.")
    fichier.config(text=f"Fichier : {os.path.basename(chemin)}")
    analyser_lot(urls)


def exporter_csv():
    if lot["df"] is None:
        messagebox.showinfo("Information", "Choisissez d'abord un fichier d'URLs.")
        return
    chemin = filedialog.asksaveasfilename(
        defaultextension=".csv", initialfile="resultats_lot.csv",
        filetypes=[("Fichier CSV", "*.csv")])
    if chemin:
        lot["df"].to_csv(chemin, index=False, encoding="utf-8-sig")
        resume.config(text=resume.cget("text") + "  Résultats enregistrés.")


# ---------- Fenêtre principale ----------
fen = tk.Tk()
fen.title("Détection des URLs de phishing")
fen.geometry("980x840")
fen.minsize(900, 780)

tk.Button(fen, text="Quitter", command=fen.destroy, bg="firebrick", fg="white",
          activebackground="darkred", activeforeground="white",
          font=("Arial", 10, "bold"), padx=15).pack(side="bottom", pady=6)

onglets = ttk.Notebook(fen)
onglets.pack(fill="both", expand=True, padx=8, pady=(8, 0))
onglet1 = tk.Frame(onglets)
onglet2 = tk.Frame(onglets)
onglets.add(onglet1, text="  Analyse d'une URL  ")
onglets.add(onglet2, text="  Analyse par lot  ")

# ----- Onglet 1 : une URL -----
centre = tk.Frame(onglet1)
centre.pack(expand=True)

tk.Label(centre, text="Analyser une URL", font=("Arial", 26, "bold")).pack(pady=(0, 15))
tk.Label(centre, text="Veuillez entrer le lien (URL), s'il vous plaît.",
         font=("Arial", 11)).pack(pady=(0, 6))

champ = tk.Entry(centre, width=60, font=("Arial", 11))
champ.pack()
champ.bind("<Return>", analyser)

boutons = tk.Frame(centre)
boutons.pack(pady=8)
tk.Button(boutons, text="Analyser", command=analyser, bg="green", fg="white",
          activebackground="darkgreen", activeforeground="white",
          font=("Arial", 11, "bold"), padx=15).pack(side="left", padx=5)
tk.Button(boutons, text="Coller", command=coller, bg=BLEU, fg="white",
          activebackground="#0D47A1", activeforeground="white",
          font=("Arial", 11, "bold"), padx=15).pack(side="left", padx=5)
tk.Button(boutons, text="Effacer", command=effacer, bg=GRIS, fg="white",
          activebackground="dimgray", activeforeground="white",
          font=("Arial", 11, "bold"), padx=15).pack(side="left", padx=5)

resultat = tk.Label(centre, font=("Arial", 14, "bold"))
resultat.pack(pady=(4, 2))
barre = tk.Canvas(centre, width=LARGEUR_BARRE, height=22, highlightthickness=0)
barre.pack()
legende = tk.Label(centre, font=("Arial", 10))
legende.pack()

# Zone affichée après l'analyse : caractéristiques (gauche) et rapport (droite)
zone = tk.Frame(centre)
cadre_details = tk.Frame(zone, highlightbackground="black", highlightthickness=1)
tk.Label(cadre_details, text="Caractéristiques", font=("Arial", 10, "bold")).pack(pady=(8, 0))
details = tk.Label(cadre_details, justify="left", padx=15, pady=8, font=("Arial", 9))
details.pack()
cadre_details.pack(side="left", anchor="n", padx=8)

cadre_rapport = tk.Frame(zone, highlightbackground="black", highlightthickness=1)
tk.Label(cadre_rapport, text="Rapport d'analyse", font=("Arial", 10, "bold")).pack(pady=(8, 0))
texte_rapport = tk.Label(cadre_rapport, justify="left", anchor="w", wraplength=460,
                         padx=15, pady=8, font=("Arial", 9))
texte_rapport.pack(anchor="w")
cadre_rapport.pack(side="left", anchor="n", padx=8)

actions = tk.Frame(centre)
actions.pack(pady=4)
tk.Button(actions, text="Copier le résultat", command=copier_resultat,
          font=("Arial", 10)).pack(side="left", padx=5)
tk.Button(actions, text="Exporter le rapport", command=exporter_rapport,
          font=("Arial", 10)).pack(side="left", padx=5)
statut = tk.Label(centre, font=("Arial", 9, "italic"), fg=GRIS)
statut.pack()

tk.Label(centre, text="Historique (double-clic pour réanalyser)",
         font=("Arial", 10, "bold")).pack(pady=(6, 2))
liste = tk.Listbox(centre, height=4, width=95, font=("Arial", 9))
liste.pack()
liste.bind("<Double-Button-1>", rejouer)

# ----- Onglet 2 : analyse par lot -----
tk.Label(onglet2, text="Analyse par lot", font=("Arial", 22, "bold")).pack(pady=(15, 2))
tk.Label(onglet2, text="Choisissez un fichier .txt (une URL par ligne) ou .csv (colonne « URL »).",
         font=("Arial", 11)).pack()

barre_lot = tk.Frame(onglet2)
barre_lot.pack(pady=8)
tk.Button(barre_lot, text="Choisir un fichier", command=choisir_fichier, bg="green", fg="white",
          activebackground="darkgreen", activeforeground="white",
          font=("Arial", 11, "bold"), padx=15).pack(side="left", padx=5)
tk.Button(barre_lot, text="Exporter en CSV", command=exporter_csv, bg=BLEU, fg="white",
          activebackground="#0D47A1", activeforeground="white",
          font=("Arial", 11, "bold"), padx=15).pack(side="left", padx=5)
fichier = tk.Label(onglet2, font=("Arial", 10, "italic"))
fichier.pack()

cadre_tableau = tk.Frame(onglet2)
cadre_tableau.pack(fill="both", expand=True, padx=15, pady=8)
tableau = ttk.Treeview(cadre_tableau, columns=("url", "resultat", "proba"), show="headings")
tableau.heading("url", text="URL")
tableau.heading("resultat", text="Résultat")
tableau.heading("proba", text="Phishing (%)")
tableau.column("url", width=500)
tableau.column("resultat", width=180, anchor="center")
tableau.column("proba", width=100, anchor="center")
tableau.tag_configure("phishing", foreground="red")
tableau.tag_configure("legitime", foreground="green")
tableau.tag_configure("invalide", foreground="gray")
defilement = ttk.Scrollbar(cadre_tableau, orient="vertical", command=tableau.yview)
tableau.configure(yscrollcommand=defilement.set)
tableau.pack(side="left", fill="both", expand=True)
defilement.pack(side="right", fill="y")
resume = tk.Label(onglet2, font=("Arial", 10, "bold"), wraplength=900)
resume.pack(pady=(0, 8))

fen.mainloop()
