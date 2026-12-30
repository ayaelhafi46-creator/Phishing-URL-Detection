"""Nettoyage du dataset PhiUSIIL Phishing URL (label : 1 = légitime, 0 = phishing)."""
import pandas as pd

ENTREE = "PhiUSIIL_Phishing_URL_Dataset.csv"
SORTIE = "PhiUSIIL_clean.csv"

# 1. Chargement (utf-8-sig retire le BOM éventuel)
df = pd.read_csv(ENTREE, encoding="utf-8-sig")
print("Dimensions initiales :", df.shape)

# 2. Contrôles
print("Valeurs manquantes :", df.isna().sum().sum())
print("Lignes identiques  :", df.duplicated().sum())
print("URL en double      :", df["URL"].duplicated().sum())
conflits = (df.groupby("URL")["label"].nunique() > 1).sum()
print("URL avec labels contradictoires :", conflits)

# 3. Espaces superflus dans les colonnes texte
for col in ["URL", "Domain", "TLD", "Title"]:
    df[col] = df[col].str.strip()

# 4. Suppression des URL en double (première occurrence conservée)
df = df.drop_duplicates(subset="URL", keep="first")

# 5. Suppression de l'identifiant technique, sans valeur prédictive
df = df.drop(columns="FILENAME").reset_index(drop=True)

# 6. Validation des variables binaires et des ratios
binaires = [c for c in df.select_dtypes("number") if set(df[c].unique()) <= {0, 1}]
ratios = [c for c in df.columns if "Ratio" in c]
assert df[ratios].apply(lambda s: s.between(0, 1).all()).all(), "Ratio hors [0, 1]"
assert df["label"].isin([0, 1]).all(), "Label invalide"
print("Variables binaires validées :", len(binaires))

# 7. Export
df.to_csv(SORTIE, index=False, encoding="utf-8")
print("Dimensions finales :", df.shape)
print(df["label"].value_counts())

# 8. Diagnostics pour la modélisation (rien n'est modifié)
corr = df.select_dtypes("number").corr()
print(corr["label"].drop("label").abs().sort_values(ascending=False).head(5))
