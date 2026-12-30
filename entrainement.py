import joblib
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from features import features, hote

df = pd.read_csv("PhiUSIIL_clean.csv", usecols=["URL", "label"])
df["hote"] = df.URL.map(hote)
df = df[df.hote != ""].drop_duplicates("hote").reset_index(drop=True)
X = pd.DataFrame([features(u) for u in df.URL])
y = df.label  # 0 = phishing, 1 = légitime

# Groupes = deux dernières parties de l'hôte (approximation du domaine)
groupes = df.hote.map(lambda h: ".".join(h.split(".")[-2:]))
train, reste = next(GroupShuffleSplit(1, test_size=0.3, random_state=42).split(X, y, groupes))
a, b = next(GroupShuffleSplit(1, test_size=0.5, random_state=42).split(reste, groups=groupes.iloc[reste]))
val, test = reste[a], reste[b]

modeles = {
    "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
    "Decision Tree": DecisionTreeClassifier(max_depth=12, random_state=42),
    "Random Forest": RandomForestClassifier(n_estimators=100, max_depth=16, n_jobs=-1, random_state=42),
    "Gradient Boosting": GradientBoostingClassifier(random_state=42),
}

def mesures(m, idx):
    p = m.predict(X.iloc[idx])
    return {"accuracy": accuracy_score(y.iloc[idx], p),
            "precision": precision_score(y.iloc[idx], p, pos_label=0),
            "recall": recall_score(y.iloc[idx], p, pos_label=0),
            "f1": f1_score(y.iloc[idx], p, pos_label=0)}

resultats = {}
for nom, m in modeles.items():
    m.fit(X.iloc[train], y.iloc[train])
    resultats[nom] = mesures(m, val)
tableau = pd.DataFrame(resultats).T
print("Validation :\n", tableau.round(4))

meilleur = tableau.f1.idxmax()
print("\nMeilleur :", meilleur, "\nTest :", {k: round(v, 4) for k, v in mesures(modeles[meilleur], test).items()})
print(confusion_matrix(y.iloc[test], modeles[meilleur].predict(X.iloc[test])))
tableau.to_csv("resultats_modeles.csv")
# "mediane" = valeur typique de chaque caractéristique, utilisée pour expliquer la prédiction
joblib.dump({"modele": modeles[meilleur], "nom": meilleur, "mediane": X.median().to_dict()},
            "modele.joblib", compress=3)
