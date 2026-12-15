"""
Modèle de prédiction du score d'attractivité

Étape 1 : python score_attractivite.py base_attractivite_communes.csv
          -> calcule le score d'attractivité (base_score_attractivite.csv)
Étape 2 : python modele_score.py base_attractivite_communes.csv base_score_attractivite.csv
          -> apprend à prédire ce score à partir des variables BRUTES de la base

Méthode :
  - cible : "Score global" (0-100)
  - variables : données brutes des 4 piliers (économie, accessibilité, environnement,
    équipements) + population
  - découpage apprentissage 80 % / test 20 %
  - comparaison de 3 modèles par validation croisée (Ridge, forêt aléatoire,
    gradient boosting), évaluation du meilleur sur le test
  - importance des piliers, prédiction pour toutes les communes
Sorties : predictions_score.csv, modele_score.joblib
"""
import sys
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import RidgeCV
from sklearn.metrics import r2_score, mean_absolute_error
from sklearn.model_selection import train_test_split, KFold, cross_val_score, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 0
base = sys.argv[1] if len(sys.argv) > 1 else "base_attractivite_communes.csv"
scores = sys.argv[2] if len(sys.argv) > 2 else "base_score_attractivite.csv"

d = pd.read_csv(base, sep=";", dtype={"CODE_COMMUNE": str})
s = pd.read_csv(scores, sep=";", dtype={"Code commune": str})
d = d.merge(s[["Code commune", "Score global"]], left_on="CODE_COMMUNE",
            right_on="Code commune", how="inner")

# ---------------------------------------------------------------------------
# 1. Variables explicatives (données brutes, par pilier)
# ---------------------------------------------------------------------------
PILIERS = {
    "Économie": ["niveau_vie_median_eur", "taux_chomage_pct", "nb_actifs_15_64"],
    "Accessibilité": ["nb_arrets_bus", "nb_gares", "aeroport",
                      "dist_ville_25k_km", "dist_urgences_km"],
    "Environnement": ["dist_mer_km", "commune_littorale"],
    "Équipements": ["nb_ecole_maternelle", "nb_ecole_elementaire", "nb_college", "nb_lycee",
                    "nb_generalistes", "nb_specialistes", "nb_pharmacies",
                    "commerce_boucherie", "commerce_boulangerie", "commerce_epicerie",
                    "commerce_restaurant", "commerce_superette", "commerce_supermarche",
                    "culture_diversite", "sport_diversite"],
    "Taille": ["population"],
}
FEATURES = [c for cols in PILIERS.values() for c in cols]
X, y = d[FEATURES], d["Score global"]

# ---------------------------------------------------------------------------
# 2. Découpage apprentissage / test
# ---------------------------------------------------------------------------
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=SEED,
                                          stratify=d["DEP"])
print(f"Apprentissage : {len(X_tr)} communes | Test : {len(X_te)} communes\n")

# ---------------------------------------------------------------------------
# 3. Comparaison des modèles (validation croisée 5 plis sur l'apprentissage)
# ---------------------------------------------------------------------------
def candidats():
    return {
        "Régression Ridge": make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 20))),
        "Forêt aléatoire": RandomForestRegressor(n_estimators=400, min_samples_leaf=2,
                                                 random_state=SEED, n_jobs=-1),
        "Gradient boosting": HistGradientBoostingRegressor(max_iter=500, learning_rate=0.05,
                                                           max_leaf_nodes=15, min_samples_leaf=10,
                                                           random_state=SEED),
    }

cv = KFold(5, shuffle=True, random_state=SEED)
resultats = {}
for nom, modele in candidats().items():
    resultats[nom] = cross_val_score(modele, X_tr, y_tr, cv=cv, scoring="r2").mean()
    print(f"Validation croisée  {nom:18s} R² = {resultats[nom]:.3f}")

meilleur = max(resultats, key=resultats.get)
modele = candidats()[meilleur].fit(X_tr, y_tr)

# ---------------------------------------------------------------------------
# 4. Évaluation sur le jeu de test (jamais vu pendant l'apprentissage)
# ---------------------------------------------------------------------------
pred_te = modele.predict(X_te)
print(f"\nModèle retenu : {meilleur}")
print(f"TEST  R² = {r2_score(y_te, pred_te):.3f} | "
      f"erreur moyenne = {mean_absolute_error(y_te, pred_te):.1f} points (sur 100)")

# ---------------------------------------------------------------------------
# 5. Importance des piliers (permutation sur le test)
# ---------------------------------------------------------------------------
imp = permutation_importance(modele, X_te, y_te, n_repeats=20, random_state=SEED)
imp = pd.Series(imp.importances_mean.clip(min=0), index=FEATURES)
par_pilier = pd.Series({p: imp[cols].sum() for p, cols in PILIERS.items()})
print("\nImportance des piliers dans la prédiction :")
for p, v in (par_pilier / par_pilier.sum()).sort_values(ascending=False).items():
    print(f"  {p:14s} {v:5.0%}")
print("\nVariables les plus importantes :")
print((imp / imp.sum()).sort_values(ascending=False).head(8).map("{:.0%}".format).to_string())

# ---------------------------------------------------------------------------
# 6. Prédiction pour toutes les communes
# ---------------------------------------------------------------------------
# Prédiction "hors échantillon" : chaque commune est prédite par un modèle qui ne
# l'a pas vue (validation croisée) -> écart réel/prédit honnête
pred_all = cross_val_predict(candidats()[meilleur], X, y, cv=cv)

# Modèle final entraîné sur toutes les communes, sauvegardé pour de nouvelles prédictions
final = candidats()[meilleur].fit(X, y)
joblib.dump({"modele": final, "variables": FEATURES}, "modele_score.joblib")

sortie = pd.DataFrame({
    "Commune": d["COMMUNE"],
    "Dép.": d["DEP"],
    "Score réel": y.round(1),
    "Score prédit": np.clip(pred_all, 0, 100).round(1),
    "Écart (prédit - réel)": (np.clip(pred_all, 0, 100) - y).round(1),
    "Population": d["population"],
    "Code commune": d["CODE_COMMUNE"],
})
sortie.insert(0, "Rang prédit", sortie["Score prédit"].rank(ascending=False, method="min").astype(int))
sortie = sortie.sort_values("Rang prédit")
sortie.to_csv("predictions_score.csv", sep=";", index=False, encoding="utf-8-sig")

print(f"\nFichier écrit : predictions_score.csv ({len(sortie)} communes)")
print("Modèle sauvegardé : modele_score.joblib")
print(sortie.head(10).to_string(index=False))

# ---------------------------------------------------------------------------
# Exemple : prédire le score d'une nouvelle commune
# ---------------------------------------------------------------------------
# m = joblib.load("modele_score.joblib")
# nouvelle = pd.DataFrame([{...valeurs des variables...}])[m["variables"]]
# print(m["modele"].predict(nouvelle))
