"""
Score d'attractivité des communes (Charente-Maritime, Creuse, Dordogne)

Approche 1 : indice composite (4 piliers, poids égaux) -> score 0-100 et classement
Approche 2 : modèle supervisé sur une cible indirecte (log du prix m² médian des maisons)
             -> sert uniquement à valider l'indice (résultats affichés, non exportés)

Usage : python score_attractivite.py base_attractivite_communes.csv
Sortie : base_score_attractivite.csv (séparateur ;)
"""
import sys
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import KFold, GroupKFold, cross_val_predict
from sklearn.inspection import permutation_importance
from sklearn.metrics import r2_score

chemin = sys.argv[1] if len(sys.argv) > 1 else "base_attractivite_communes.csv"
d = pd.read_csv(chemin, sep=";", dtype={"CODE_COMMUNE": str})

# ---------------------------------------------------------------------------
# 1. Préparation des indicateurs
# ---------------------------------------------------------------------------
# Chômage lissé : dans les petites communes, le taux est très bruité.
# On le "tire" vers la moyenne du département, d'autant plus que la commune
# a peu d'actifs (K = nombre d'actifs fictifs au taux départemental).
K = 50
chom_dep = d.groupby("DEP")["nb_chomeurs_15_64"].sum()
actifs_dep = d.groupby("DEP")["nb_actifs_15_64"].sum()
taux_dep = d["DEP"].map(chom_dep / actifs_dep)
d["chomage_lisse"] = 100 * (d["nb_chomeurs_15_64"] + K * taux_dep) / (d["nb_actifs_15_64"] + K)

# --- Correction du biais de taille : on mesure la VARIÉTÉ de l'offre, pas le NOMBRE ---
# Compter les équipements favorise mécaniquement les grandes villes ; les rapporter à
# la population favorise les très petites communes (1 équipement pour 100 hab.).
# On compte donc les TYPES présents dans la commune.
def nb_types(colonnes):
    return (d[colonnes] > 0).sum(axis=1)

d["types_ecoles"] = nb_types(["nb_ecole_maternelle", "nb_ecole_elementaire", "nb_college", "nb_lycee"])
d["types_sante"] = nb_types(["nb_generalistes", "nb_specialistes", "nb_pharmacies"])
d["types_commerces"] = nb_types(["commerce_boucherie", "commerce_boulangerie", "commerce_epicerie",
                                 "commerce_restaurant", "commerce_superette", "commerce_supermarche"])
d["types_transport"] = nb_types(["nb_arrets_bus", "nb_gares", "aeroport"])

# Indicateurs par pilier : (colonne, sens). +1 = plus c'est haut, mieux c'est.
# Exclus volontairement : budget par habitant (trop instable dans les petites
# communes) et taux de vacance (imputé pour ~62 % des communes).
PILIERS = {
    "economie": [("niveau_vie_median_eur", +1), ("chomage_lisse", -1)],
    "accessibilite": [("types_transport", +1), ("dist_ville_25k_km", -1),
                      ("dist_urgences_km", -1)],
    "environnement": [("dist_mer_km", -1), ("commune_littorale", +1)],
    "equipements": [("types_sante", +1), ("types_commerces", +1), ("types_ecoles", +1),
                    ("culture_diversite", +1), ("sport_diversite", +1)],
}

# ---------------------------------------------------------------------------
# 2. Approche 1 : indice composite
# ---------------------------------------------------------------------------
def percentile(serie, sens):
    """Normalisation par rangs sur 0-100 (robuste aux valeurs extrêmes)."""
    r = (serie * sens).rank(pct=True, method="average")
    return 100 * (r - r.min()) / (r.max() - r.min())

for pilier, indicateurs in PILIERS.items():
    d[f"score_{pilier}"] = np.mean([percentile(d[c], s) for c, s in indicateurs], axis=0)

cols_piliers = [f"score_{p}" for p in PILIERS]
d["score_global"] = d[cols_piliers].mean(axis=1)          # poids égaux : 25 % chacun
d["rang"] = d["score_global"].rank(ascending=False, method="min").astype(int)

# --- Comparaison à taille égale ---
# a) Strates de population et rang à l'intérieur de chaque strate
d["strate"] = pd.cut(d["population"], bins=[0, 500, 2000, 10000, np.inf],
                     labels=["< 500 hab.", "500 - 2 000 hab.", "2 000 - 10 000 hab.", "> 10 000 hab."])
d["rang_strate"] = d.groupby("strate", observed=True)["score_global"] \
                    .rank(ascending=False, method="min").astype(int)

# b) Score à taille égale : écart (en points) entre le score de la commune et le
#    score attendu pour sa population (régression du score sur log(population)).
#    > 0 : mieux que les communes de même taille ; < 0 : moins bien.
logpop = np.log(d["population"])
pente, constante = np.polyfit(logpop, d["score_global"], 1)
d["ecart_taille"] = d["score_global"] - (constante + pente * logpop)

# ---------------------------------------------------------------------------
# 3. Approche 2 : modèle sur log(prix m²) pour valider le score
# ---------------------------------------------------------------------------
# On n'entraîne que sur les prix fiables (au moins 5 ventes, prix non imputé)
fiable = (d["nb_ventes_maisons"] >= 5) & (d["prix_maison_impute"] == 0)
features = [c for indicateurs in PILIERS.values() for c, _ in indicateurs]
X = d[features]
y = np.log(d["prix_m2_maison_median"])
Xf, yf, groupes = X[fiable], y[fiable], d.loc[fiable, "DEP"]

rf = RandomForestRegressor(n_estimators=500, min_samples_leaf=5, random_state=0, n_jobs=-1)

# Validation croisée aléatoire (5 plis), puis par département (plus exigeante :
# on prédit un département entier sans l'avoir vu à l'entraînement)
pred_cv = cross_val_predict(rf, Xf, yf, cv=KFold(5, shuffle=True, random_state=0))
pred_dep = cross_val_predict(rf, Xf, yf, cv=GroupKFold(3), groups=groupes)
err = np.median(np.abs(np.exp(pred_cv) / np.exp(yf) - 1))
print(f"Modèle prix - CV aléatoire     : R² = {r2_score(yf, pred_cv):.2f}, erreur médiane = {err:.0%}")
print(f"Modèle prix - CV par département : R² = {r2_score(yf, pred_dep):.2f}")

# Importance des piliers pour expliquer le prix (information, pas utilisée
# pour le classement : le prix reflète surtout la proximité de la mer)
rf.fit(Xf, yf)
imp = permutation_importance(rf, Xf, yf, n_repeats=10, random_state=0)
imp_var = pd.Series(imp.importances_mean.clip(min=0), index=features)
poids = pd.Series({p: imp_var[[c for c, _ in ind]].sum() for p, ind in PILIERS.items()})
print("\nPart de chaque pilier dans l'explication du prix :")
print((poids / poids.sum()).round(2).to_string())

rho = spearmanr(d.loc[fiable, "score_global"], y[fiable]).statistic
print(f"\nCorrélation (Spearman) score global / prix : {rho:.2f}")

# Contrôle du biais de taille : lien entre chaque score et la population
print("\nLien avec la population (Spearman) :")
for c in cols_piliers + ["score_global"]:
    print(f"  {c:22s} {spearmanr(d[c], d['population']).statistic:.2f}")

# ---------------------------------------------------------------------------
# 4. Export
# ---------------------------------------------------------------------------
sortie = pd.DataFrame({
    "Rang": d["rang"],
    "Commune": d["COMMUNE"],
    "Dép.": d["DEP"],
    "Score global": d["score_global"],
    "Économie": d["score_economie"],
    "Accessibilité": d["score_accessibilite"],
    "Environnement": d["score_environnement"],
    "Équipements": d["score_equipements"],
    "Population": d["population"],
    "Strate": d["strate"],
    "Rang dans la strate": d["rang_strate"],
    "Écart à taille égale (pts)": d["ecart_taille"],
    "Code commune": d["CODE_COMMUNE"],
}).sort_values("Rang").round(1)

sortie.to_csv("base_score_attractivite.csv", sep=";", index=False, encoding="utf-8-sig")
print(f"\nFichier écrit : base_score_attractivite.csv ({len(sortie)} communes)")
print(sortie.head(10)[["Rang", "Commune", "Dép.", "Score global"]].to_string(index=False))
