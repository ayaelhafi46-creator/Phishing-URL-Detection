"""Rapport d'analyse : explique la prédiction du modèle pour une URL.

Principe : pour chaque caractéristique, on remplace sa valeur par la valeur typique
(médiane du dataset) et on mesure de combien la probabilité de phishing change.
Si elle baisse, la caractéristique augmentait le risque ; si elle monte, elle le réduisait.
"""
import pandas as pd

LIBELLES = {
    "longueur": "Longueur du nom d'hôte",
    "nb_points": "Nombre de points",
    "nb_tirets": "Nombre de tirets",
    "nb_chiffres": "Nombre de chiffres",
    "ratio_chiffres": "Proportion de chiffres",
    "entropie": "Entropie des caractères",
    "long_max_partie": "Plus longue partie du nom",
    "long_tld": "Longueur de l'extension",
    "est_ip": "Adresse IP à la place du nom",
    "punycode": "Caractères spéciaux (punycode)",
    "nb_mots_suspects": "Mots suspects (login, bank...)",
    "raccourcisseur": "Raccourcisseur de lien",
}

# Raisons affichées seulement quand la valeur dépasse la valeur typique ET augmente le risque
RAISONS = {
    "longueur": "un nom très long peut masquer la vraie destination",
    "nb_points": "de nombreux sous-domaines peuvent cacher le vrai domaine",
    "nb_tirets": "les noms imitant une marque contiennent souvent des tirets",
    "nb_chiffres": "les chiffres sont fréquents dans les noms générés automatiquement",
    "ratio_chiffres": "une forte proportion de chiffres est inhabituelle pour un site connu",
    "entropie": "un nom d'apparence aléatoire est souvent généré automatiquement",
    "est_ip": "un site légitime utilise rarement une adresse IP à la place d'un nom",
    "punycode": "des caractères spéciaux peuvent imiter le nom d'un site connu",
    "nb_mots_suspects": "des mots comme login ou bank servent à inspirer confiance",
    "raccourcisseur": "un lien raccourci cache la destination réelle",
}

SEUIL = 0.01  # effet minimal (1 point de probabilité) pour être mentionné


def valeur(cle, v):
    if cle in ("est_ip", "punycode", "raccourcisseur"):
        return "Oui" if v else "Non"
    if cle == "ratio_chiffres":
        return f"{v:.0%}"
    if cle == "entropie":
        return f"{v:.2f}"
    return f"{v:g}"


def effets(f, modele, mediane):
    """Effet de chaque caractéristique : > 0 = augmente le risque de phishing."""
    X = pd.DataFrame([f] * (len(f) + 1)).astype(float)
    for i, k in enumerate(f, start=1):
        X.loc[i, k] = mediane[k]
    p = modele.predict_proba(X)[:, 0]  # colonne 0 = phishing
    return {k: p[0] - p[i] for i, k in enumerate(f, start=1)}


def rapport(f, p_phishing, modele, mediane, n=3):
    e = effets(f, modele, mediane)
    risque = sorted((k for k in e if e[k] > SEUIL), key=lambda k: -e[k])[:n]
    rassurant = sorted((k for k in e if e[k] < -SEUIL), key=lambda k: e[k])[:n]

    if p_phishing >= 0.5:
        lignes = [f"Verdict : phishing probable ({p_phishing:.1%})"]
    else:
        lignes = [f"Verdict : probablement légitime ({1 - p_phishing:.1%})"]

    lignes += ["", "Éléments qui augmentent le risque :"]
    for k in risque:
        txt = f"  - {LIBELLES[k]} : {valeur(k, f[k])} (typique : {valeur(k, mediane[k])})"
        if f[k] > mediane[k] and k in RAISONS:
            txt += f", {RAISONS[k]}"
        lignes.append(txt)
    if not risque:
        lignes.append("  - Aucun élément ne se démarque nettement.")

    lignes += ["", "Éléments qui réduisent le risque (selon le modèle) :"]
    for k in rassurant:
        lignes.append(f"  - {LIBELLES[k]} : {valeur(k, f[k])} (typique : {valeur(k, mediane[k])})")
    if not rassurant:
        lignes.append("  - Aucun élément ne se démarque nettement.")

    lignes.append("")
    if p_phishing >= 0.5:
        lignes.append("Conseil : n'ouvrez pas ce lien et ne saisissez aucune information.")
    else:
        lignes.append("Conseil : restez prudent, ce résultat ne garantit pas la sécurité du lien.")
    lignes.append("Explication basée sur l'effet de chaque caractéristique sur la prédiction du modèle.")
    return "\n".join(lignes)
