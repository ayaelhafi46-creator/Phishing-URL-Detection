"""Analyse d'un fichier contenant plusieurs URLs (analyse par lot)."""
import pandas as pd

from features import features, hote

SEUIL = 0.5  # probabilité de phishing à partir de laquelle l'URL est signalée


def lire_urls(chemin):
    """Lit un .txt (une URL par ligne) ou un .csv (colonne « URL », sinon la 1re colonne)."""
    if chemin.lower().endswith(".csv"):
        df = pd.read_csv(chemin, dtype=str, encoding="utf-8-sig")
        col = next((c for c in df.columns if c.strip().lower() == "url"), df.columns[0])
        urls = df[col].dropna().tolist()
    else:
        with open(chemin, encoding="utf-8-sig") as fichier:
            urls = fichier.read().splitlines()
    urls = [u.strip() for u in urls if u and u.strip()]
    return list(dict.fromkeys(urls))  # supprime les doublons en gardant l'ordre


def analyser_urls(urls, modele):
    """Retourne un tableau : URL, Résultat, Proba_phishing."""
    valides = [u for u in urls if "." in hote(u)]
    proba = {}
    if valides:
        X = pd.DataFrame([features(u) for u in valides])
        proba = dict(zip(valides, modele.predict_proba(X)[:, 0]))
    lignes = []
    for u in urls:
        if u not in proba:
            lignes.append((u, "URL invalide", None))
        elif proba[u] >= SEUIL:
            lignes.append((u, "Phishing probable", proba[u]))
        else:
            lignes.append((u, "Probablement légitime", proba[u]))
    return pd.DataFrame(lignes, columns=["URL", "Résultat", "Proba_phishing"])
