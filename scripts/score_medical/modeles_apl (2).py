"""
Deux modèles de machine learning pour estimer l'APL aux médecins généralistes
=============================================================================

OBJECTIF
  Prédire l'APL officielle de la DREES à partir de données publiques
  (médecins BPE, population par âge, distances, équipements de santé).
  Intérêt : la DREES utilise des données non publiques (activité réelle de
  chaque médecin, distancier routier). Le modèle apprend à "corriger"
  notre calcul simplifié pour se rapprocher de l'APL officielle.

PRÉ-REQUIS : lancer d'abord calcul_apl.py (il crée apl_calculee_vs_officielle.csv)

MODÈLE 1 – Régression Ridge (linéaire, régularisée)
  APL ≈ b0 + b1 × variable1 + b2 × variable2 + ...
  + simple, rapide, chaque coefficient s'interprète
  - ne voit que des relations en ligne droite

MODÈLE 2 – Forêt aléatoire (Random Forest)
  Moyenne de 500 arbres de décision, chacun appris sur un échantillon différent.
  + capte les effets non linéaires et les seuils (ex. "0 médecin à moins de 10 min")
  - moins facile à interpréter (on utilise l'importance des variables)

RÉFÉRENCE : notre formule 2SFCA seule (APL calculée recalée).
Un modèle n'est utile que s'il fait mieux que cette référence.

VALIDATION SPATIALE
  Deux communes voisines ont presque la même APL. Avec un découpage au hasard,
  le modèle "triche" en s'appuyant sur la voisine présente dans le train.
  On découpe donc le territoire en 10 zones géographiques (k-means sur les
  coordonnées) : le modèle est testé sur une zone qu'il n'a jamais vue.
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.cluster import KMeans
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.linear_model import RidgeCV
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error

os.chdir(os.path.dirname(os.path.abspath(__file__)))
SEED = 42
MIN_PAR_KM = 1.78

# ---------------------------------------------------------------------------
# 1. Données
# ---------------------------------------------------------------------------
base = pd.read_csv("donnees_fusionnees_communes_3_coordonnees.csv", sep=";",
                   encoding="utf-8-sig", dtype={"COM": str})
base["COM"] = base["COM"].str.zfill(5)
calc = pd.read_csv("apl_calculee_vs_officielle.csv", sep=";", encoding="utf-8-sig",
                   dtype={"COM": str})[["COM", "nb_medecins", "APL_calculee_recalee", "bordure"]]
df = base.merge(calc, on="COM", how="inner", validate="1:1")
df = df.rename(columns={"APL aux médecins généralistes": "APL_officielle",
                        "Population standardisée 2022 pour la médecine générale": "pop_std",
                        "Population totale 2022": "pop_totale"})
print(f"{len(df)} communes")

# ---------------------------------------------------------------------------
# 2. Variables explicatives (toutes publiques, aucune n'est l'APL officielle)
# ---------------------------------------------------------------------------
# a) Accès géographique aux médecins : combien de médecins à moins de 10 / 15 / 20 min ?
lat = np.radians(df["latitude"].to_numpy())
lon = np.radians(df["longitude"].to_numpy())
a = (np.sin((lat[:, None] - lat[None, :]) / 2) ** 2
     + np.cos(lat[:, None]) * np.cos(lat[None, :]) * np.sin((lon[:, None] - lon[None, :]) / 2) ** 2)
temps = 6371 * 2 * np.arcsin(np.sqrt(a)) * MIN_PAR_KM
med = df["nb_medecins"].to_numpy()
pop = df["pop_std"].to_numpy()

for t in (10, 15, 20):
    proche = temps <= t
    df[f"medecins_{t}min"] = proche @ med
    df[f"pop_{t}min"] = proche @ pop
df["medecins_pour_1000hab_20min"] = df["medecins_20min"] / df["pop_20min"] * 1000
temps_med = np.where(med[None, :] > 0, temps, np.inf)
df["temps_medecin_proche_min"] = temps_med.min(axis=1)

# b) Population : taille et structure par âge
df["log_pop"] = np.log(df["pop_totale"])
for tranche, nom in [("P22_POP0014", "part_0014"), ("P22_POP6074", "part_6074"),
                    ("P22_POP75P", "part_75plus")]:
    df[nom] = df[tranche] / df["P22_POP"] * 100
df["ratio_besoin_age"] = df["pop_std"] / df["pop_totale"]   # >1 : population qui consulte plus

# c) Offre de santé locale
df["log_medecins_commune"] = np.log1p(df["nb_medecins"])

variables = [
    "APL_calculee_recalee",                       # notre formule 2SFCA
    "log_medecins_commune", "medecins_10min", "medecins_15min", "medecins_20min",
    "medecins_pour_1000hab_20min", "temps_medecin_proche_min",
    "log_pop", "part_0014", "part_6074", "part_75plus", "ratio_besoin_age",
    "nb_maisons_sante", "nb_pharmacies", "dist_hors_zone_km",
]
X = df[variables].replace([np.inf, -np.inf], np.nan)
y = df["APL_officielle"]

# ---------------------------------------------------------------------------
# 3. Validation croisée spatiale : 10 zones géographiques
# ---------------------------------------------------------------------------
zones = KMeans(n_clusters=10, n_init=10, random_state=SEED).fit_predict(
    df[["latitude", "longitude"]])
cv = GroupKFold(n_splits=10)

modeles = {
    "Ridge (linéaire)": Pipeline([
        ("imput", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("ridge", RidgeCV(alphas=np.logspace(-3, 3, 13))),
    ]),
    "Forêt aléatoire": Pipeline([
        ("imput", SimpleImputer(strategy="median")),
        ("rf", RandomForestRegressor(n_estimators=500, min_samples_leaf=5,
                                     max_features=0.5, random_state=SEED, n_jobs=-1)),
    ]),
}

def scores(vrai, pred):
    return {"R²": r2_score(vrai, pred),
            "MAE": mean_absolute_error(vrai, pred),
            "RMSE": mean_squared_error(vrai, pred) ** 0.5,
            "accord sous-dense": ((vrai < 2.5) == (pred < 2.5)).mean()}

resultats = {"Formule 2SFCA seule (référence)": scores(y, df["APL_calculee_recalee"])}
predictions = {}
for nom, modele in modeles.items():
    pred = cross_val_predict(modele, X, y, cv=cv, groups=zones)
    predictions[nom] = pred
    resultats[nom] = scores(y, pred)

tableau = pd.DataFrame(resultats).T
print("\n=== Résultats en validation croisée spatiale (10 zones) ===")
print("R² : part de l'APL expliquée (1 = parfait) | MAE / RMSE : erreur moyenne")
print(tableau.round(3).to_string())

# ---------------------------------------------------------------------------
# 4. Interprétation
# ---------------------------------------------------------------------------
ridge = modeles["Ridge (linéaire)"].fit(X, y)
coefs = pd.Series(ridge.named_steps["ridge"].coef_, index=variables).sort_values()
print("\n=== Ridge : coefficients (variables standardisées) ===")
print(coefs.round(3).to_string())

rf = modeles["Forêt aléatoire"].fit(X, y)
imp = permutation_importance(rf, X, y, n_repeats=10, random_state=SEED, n_jobs=-1)
importance = pd.Series(imp.importances_mean, index=variables).sort_values()
print("\n=== Forêt aléatoire : importance des variables (baisse de R² si on la mélange) ===")
print(importance.round(3).to_string())

# ---------------------------------------------------------------------------
# 5. Graphiques + export
# ---------------------------------------------------------------------------
fig, axes = plt.subplots(1, 3, figsize=(15, 4.8))
series = [("Formule 2SFCA", df["APL_calculee_recalee"])] + list(predictions.items())
lim = y.quantile(0.995) * 1.1
for ax, (nom, pred) in zip(axes, series):
    ax.scatter(y, pred, s=8, alpha=0.5, color="#2a7ab9")
    ax.plot([0, lim], [0, lim], "k--", lw=1)
    ax.set_xlim(0, lim); ax.set_ylim(0, lim)
    ax.set_title(f"{nom}\nR² = {r2_score(y, pred):.2f}")
    ax.set_xlabel("APL officielle (DREES)")
axes[0].set_ylabel("APL estimée")
plt.tight_layout()
plt.savefig("modeles_apl_comparaison.png", dpi=120)

fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
axes[0].barh(coefs.index, coefs.values,
             color=np.where(coefs.values > 0, "#2a7ab9", "#c0504d"))
axes[0].axvline(0, color="black", lw=0.8)
axes[0].set_title("Ridge : coefficients")
axes[1].barh(importance.index, importance.values, color="#2a7ab9")
axes[1].set_title("Forêt aléatoire : importance des variables")
plt.tight_layout()
plt.savefig("modeles_apl_variables.png", dpi=120)

df["APL_pred_ridge"] = predictions["Ridge (linéaire)"]
df["APL_pred_foret"] = predictions["Forêt aléatoire"]
df[["COM", "Commune", "APL_officielle", "APL_calculee_recalee",
    "APL_pred_ridge", "APL_pred_foret"]].round(3).to_csv(
    "modeles_apl_predictions.csv", sep=";", index=False, encoding="utf-8-sig")
print("\nFichiers créés : modeles_apl_predictions.csv, modeles_apl_comparaison.png, "
      "modeles_apl_variables.png")
