"""
===============================================================================
 PRÉDICTION DE L'APL AUX MÉDECINS GÉNÉRALISTES
 (Charente-Maritime, Creuse, Dordogne)  -  machine learning et réseau de neurones
===============================================================================

Ce que fait le script
---------------------
  1. Lit la base unique base_score_medical.csv (construire_base_medicale.py) :
     APL 2024 de la DREES, population, cabinets BPE, distances et médecins
     généralistes du RPPS (ces derniers font passer le R² de 0,39 à 0,43).
  2. Construit les variables : accès 2SFCA à 10-40 min (cabinets BPE et
     médecins RPPS), cabinets et population à proximité, temps de route, taille
     de la commune, effet de bord. Les variables testées inutiles (âge, décès,
     maisons de santé, pharmacies) ont été retirées.
  3. Compare 5 modèles sur des zones géographiques jamais vues :
       - Ridge (régression linéaire régularisée)
       - Forêt aléatoire
       - Gradient boosting (HistGradientBoosting)
       - Réseau de neurones (perceptron multicouche, « deep learning » léger)
       - Ridge + Forêt (moyenne des deux)  <- modèle retenu par défaut
  4. Vérifie l'absence de surapprentissage (écart apprentissage / test,
     test sur un département entier jamais vu).
  5. Prédit l'APL de chaque commune et, si on le demande, SIMULE l'ouverture
     d'une maison médicale (ajout de médecins dans une commune) :
     APL future = APL officielle + hausse estimée par le modèle.

Pourquoi pas un réseau de neurones plus gros ?
----------------------------------------------
  Avec 1 220 communes et une quarantaine de variables, un réseau profond
  apprend les communes par cœur. Testé : 2 couches (64, 32) fortement
  régularisées donnent R² 0,38, pas mieux que la forêt (0,39). La courbe
  d'apprentissage est plate : ce n'est pas le modèle qui limite, ce sont les
  données (cabinets au lieu de médecins et de leur activité, médecins des
  départements voisins absents).

Usage
-----
  python scripts/score_medical/prediction_apl.py
  python scripts/score_medical/prediction_apl.py --simuler 23096:3 --simuler 24037:3

  --simuler CODE:N   ajoute N médecins généralistes dans la commune CODE
                     (option répétable : une maison médicale = plusieurs médecins)

Sorties (dossier --sortie, par défaut output_score/prediction_apl)
------------------------------------------------------------------
  apl_predite.csv               APL officielle, APL prédite (hors apprentissage
                                et modèle final), erreur, par commune
  rapport_prediction_apl.txt    tout ce qui est affiché à l'écran
  fig1_comparaison_modeles.png  R² et erreur des 5 modèles, 2 tests
  fig2_reel_vs_predit.png       APL officielle contre APL prédite
  fig3_surapprentissage.png     écart apprentissage / test par modèle
  fig4_carte_erreurs.png        où le modèle se trompe
  simulation_apl.csv / fig5_simulation.png   si --simuler est utilisé

Compatible Python 3.9+ ; dépendances : numpy, pandas, matplotlib, scikit-learn.
n_jobs=1 partout : sur macOS, les calculs parallèles de joblib épuisent les
sémaphores système (erreur « No space left on device »).
"""
import argparse
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

from sklearn.base import clone
from sklearn.cluster import KMeans
from sklearn.ensemble import (HistGradientBoostingRegressor, RandomForestRegressor,
                              VotingRegressor)
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LinearRegression, RidgeCV
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import GroupKFold, cross_validate
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore", category=ConvergenceWarning)

SEED = 42
MIN_PAR_KM = 1.78        # km à vol d'oiseau -> minutes de route
SEUIL_SOUS_DENSE = 2.5   # APL < 2,5 : commune sous-dense
N_ZONES = 10             # zones géographiques de la validation
MODELE_FINAL = "Ridge + Forêt"

COULEURS = {"2SFCA seule": "#999999", "Ridge": "#257de0", "Forêt aléatoire": "#00b894",
            "Gradient boosting": "#f2a600", "Réseau de neurones": "#ee7fac",
            "Ridge + Forêt": "#6a4ce2"}
GRIS = "#666666"
DIVERGENTE = LinearSegmentedColormap.from_list(
    "bleu_rouge", ["#1757ac", "#84b9f3", "#efefef", "#f18a8a", "#b52a2b"])
plt.rcParams.update({
    "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e7e7e7", "axes.axisbelow": True,
    "axes.titlesize": 11, "axes.titleweight": "bold", "legend.frameon": False,
    "axes.edgecolor": "#c2c2c2", "xtick.color": GRIS, "ytick.color": GRIS,
    "axes.labelcolor": GRIS,
})

# =============================================================================
# 0. Arguments et journal
# =============================================================================
RACINE = Path(__file__).resolve().parents[2]   # dossier IES-Dataviz : marche quel que soit le dossier de lancement
parser = argparse.ArgumentParser(description="Prédiction de l'APL aux médecins généralistes")
parser.add_argument("base", nargs="?", default=str(RACINE / "Data/Score_Medical/base_score_medical.csv"),
                    help="base unique (construire_base_medicale.py)")
parser.add_argument("--sortie", default=str(RACINE / "output_score/prediction_apl"))
parser.add_argument("--simuler", action="append", default=[], metavar="CODE:N",
                    help="ajoute N médecins (et N cabinets) dans la commune CODE (répétable)")
args = parser.parse_args()

DOSSIER = Path(args.sortie)
DOSSIER.mkdir(parents=True, exist_ok=True)
_journal = []


def log(texte=""):
    print(texte)
    _journal.append(str(texte))


def titre(texte):
    log()
    log("=" * 79)
    log(" " + texte)
    log("=" * 79)


def arret(texte):
    log("ERREUR : " + texte)
    (DOSSIER / "rapport_prediction_apl.txt").write_text("\n".join(_journal), encoding="utf-8")
    sys.exit(1)


# =============================================================================
# 1. Données
# =============================================================================
titre("1. Chargement et contrôle des données")
chemin = Path(args.base)
if not chemin.exists():
    arret(f"fichier introuvable : {chemin}")
df = pd.read_csv(chemin, sep=";", encoding="utf-8-sig", dtype={"COM": str})
df["COM"] = df["COM"].str.zfill(5)
df = df.rename(columns={
    "APL aux médecins généralistes": "APL_officielle",
    "Population standardisée 2022 pour la médecine générale": "pop_std",
    "Population totale 2022": "pop_totale",
    "nb_cabinets_medecine_generale_BPE25": "cabinets",
})
necessaires = ["COM", "Commune", "departement", "APL_officielle", "pop_std", "pop_totale",
               "cabinets", "com_structure_proche", "commune_lon", "commune_lat",
               "duree_route_min", "dist_route_km", "dist_vol_oiseau_km"]
absentes = [c for c in necessaires if c not in df.columns]
if absentes:
    arret(f"colonnes absentes : {absentes}")
if df["COM"].duplicated().any():
    arret("codes commune en double")
if df[necessaires].isna().any().any():
    arret("valeurs manquantes : " + str(df[necessaires].isna().sum()[lambda s: s > 0].to_dict()))
if (df["pop_totale"] <= 0).any():
    arret("population nulle")
log(f"{len(df)} communes, {int(df['cabinets'].sum())} cabinets de médecine générale (BPE 2025)")
log(f"APL officielle : médiane {df['APL_officielle'].median():.2f}, "
    f"{(df['APL_officielle'] < SEUIL_SOUS_DENSE).mean():.0%} de communes sous-denses")
# Médecins généralistes de l'Annuaire santé (RPPS), en équivalent sites, cabinets de ville
AVEC_RPPS = "rpps_etp_cabinet" in df.columns
if AVEC_RPPS:
    df["medecins_rpps"] = df["rpps_etp_cabinet"].fillna(0)
    log(f"Médecins généralistes RPPS (cabinets de ville) : {df['medecins_rpps'].sum():.0f} "
        f"dans {(df['medecins_rpps'] > 0).sum()} communes")
    log("Les centres de santé sont exclus : quelques sièges départementaux y déclarent des "
        "dizaines de médecins (Ajain, Bellegarde-en-Marche).")
else:
    df["medecins_rpps"] = 0.0
    log("Pas de colonne rpps_etp_cabinet dans la base : seuls les cabinets BPE sont utilisés.")
log("Non utilisées : les APL « 65 / 62 / 60 ans ou moins » (calculées avec les mêmes "
    "données que la cible : ce serait tricher).")
log("Non utilisées car inutiles (testé : les retirer améliore légèrement le modèle) : "
    "tranches d'âge, décès, maisons de santé, pharmacies. La population standardisée "
    "(pop_std) tient déjà compte de l'âge.")

# =============================================================================
# 2. Variables
# =============================================================================
titre("2. Variables explicatives")
lat, lon = np.radians(df["commune_lat"].to_numpy()), np.radians(df["commune_lon"].to_numpy())
a = (np.sin((lat[:, None] - lat[None, :]) / 2) ** 2
     + np.cos(lat[:, None]) * np.cos(lat[None, :]) * np.sin((lon[:, None] - lon[None, :]) / 2) ** 2)
TEMPS = 6371 * 2 * np.arcsin(np.sqrt(a)) * MIN_PAR_KM     # minutes, commune x commune
POP_STD = df["pop_std"].to_numpy()
codes_zone = set(df["COM"].astype(int))


def poids_2sfca(seuil, decroissance):
    """Poids de chaque couple de communes : 1 dans la zone (2SFCA) ou gaussien (E2SFCA)."""
    if not decroissance:
        return (TEMPS <= seuil).astype(float)
    g = (np.exp(-0.5 * (TEMPS / seuil) ** 2) - np.exp(-0.5)) / (1 - np.exp(-0.5))
    return np.where(TEMPS <= seuil, g, 0.0)


POIDS = {(s, d): poids_2sfca(s, d) for s, d in
         [(10, False), (15, False), (20, False), (15, True), (20, True), (25, True),
          (30, True), (40, True)]}
PROCHE = {t: (TEMPS <= t).astype(float) for t in (10, 15, 20)}


def construire_variables(cab, temps_cabinet, med):
    """Toutes les variables pour un nombre de cabinets (BPE) et de médecins (RPPS)
    donné par commune. Appelée une fois pour les données réelles, puis à chaque
    simulation."""
    v = pd.DataFrame(index=df.index)
    for (s, d), W in POIDS.items():
        R = cab / (W @ POP_STD)                       # étape 1 : charge de chaque offre
        v[f"{'e2sfca' if d else '2sfca'}_{s}min"] = (W @ R) * 1000   # étape 2
    for t, P in PROCHE.items():
        v[f"cabinets_{t}min"] = P @ cab
    v["pop_std_10min"] = PROCHE[10] @ POP_STD
    v["pop_std_20min"] = PROCHE[20] @ POP_STD
    v["cabinets_1000hab_20min"] = v["cabinets_20min"] / v["pop_std_20min"] * 1000
    v["log_cabinets_commune"] = np.log1p(cab)
    v["presence_cabinet"] = (cab > 0).astype(int)
    v["duree_route_min"] = temps_cabinet
    v["dist_route_km"] = df["dist_route_km"]
    v["dist_vol_oiseau_km"] = df["dist_vol_oiseau_km"]
    v["log_pop"] = np.log(df["pop_totale"])
    # Retirées après test : structure par âge, décès,
    # maisons de santé, pharmacies. Les enlever ne fait pas baisser le R², au
    # contraire (0,427 -> 0,433 en zones, 0,404 -> 0,413 sur un département jamais vu).
    # effet de bord : structure de santé la plus proche hors des 3 départements
    v["bordure"] = (~df["com_structure_proche"].isin(codes_zone)).astype(int)
    if AVEC_RPPS:
        # même accès 2SFCA, mais avec les médecins RPPS au lieu des cabinets BPE
        for s in (20, 25, 30, 40):
            W = POIDS[(s, True)]
            v[f"rpps_e2sfca_{s}min"] = (W @ (med / (W @ POP_STD))) * 1000
        v["rpps_medecins_10min"] = PROCHE[10] @ med
        v["rpps_medecins_20min"] = PROCHE[20] @ med
        v["rpps_log_medecins_commune"] = np.log1p(med)
    return v.replace([np.inf, -np.inf], np.nan).fillna(0)


CAB = df["cabinets"].to_numpy(dtype=float)
MED = df["medecins_rpps"].to_numpy(dtype=float)
X = construire_variables(CAB, df["duree_route_min"].to_numpy(), MED)
y = df["APL_officielle"].to_numpy()
log(f"{X.shape[1]} variables. Corrélation avec l'APL officielle de la 2SFCA à 25 min "
    f"(cabinets BPE) : {np.corrcoef(X['e2sfca_25min'], y)[0, 1]:.2f}")
if AVEC_RPPS:
    log(f"  et de la 2SFCA à 30 min (médecins RPPS) : "
        f"{np.corrcoef(X['rpps_e2sfca_30min'], y)[0, 1]:.2f}")

# =============================================================================
# 3. Modèles
# =============================================================================
# Réglages choisis pour limiter le surapprentissage (vérifié en section 4) :
#   forêt : feuilles d'au moins 10 communes, 1/3 des variables par nœud
#   boosting : arbres de profondeur 3, pas d'apprentissage faible
#   réseau : 2 couches, forte pénalité L2 (alpha=10), arrêt précoce
ridge = Pipeline([("echelle", StandardScaler()),
                  ("ridge", RidgeCV(alphas=np.logspace(-3, 5, 17)))])
foret = RandomForestRegressor(n_estimators=500, min_samples_leaf=10, max_features=0.33,
                              random_state=SEED, n_jobs=1)
MODELES = {
    "2SFCA seule": Pipeline([("droite", LinearRegression())]),   # référence
    "Ridge": ridge,
    "Forêt aléatoire": foret,
    "Gradient boosting": HistGradientBoostingRegressor(
        learning_rate=0.05, max_iter=150, max_depth=3, min_samples_leaf=30,
        l2_regularization=1.0, random_state=SEED),
    "Réseau de neurones": Pipeline([
        ("echelle", StandardScaler()),
        ("mlp", MLPRegressor(hidden_layer_sizes=(64, 32), alpha=10.0, max_iter=3000,
                             early_stopping=True, validation_fraction=0.15,
                             n_iter_no_change=30, random_state=SEED))]),
    "Ridge + Forêt": VotingRegressor([("ridge", ridge), ("foret", foret)], n_jobs=1),
}


def colonnes(nom):
    if nom == "2SFCA seule":
        return ["rpps_e2sfca_30min"] if AVEC_RPPS else ["e2sfca_25min"]
    return list(X.columns)


# =============================================================================
# 4. Validation
# =============================================================================
titre("4. Validation sur des communes jamais vues")
lat0 = np.radians(df["commune_lat"].mean())
xy_km = np.c_[df["commune_lon"] * 111.32 * np.cos(lat0), df["commune_lat"] * 110.57]
zones = KMeans(n_clusters=N_ZONES, n_init=10, random_state=SEED).fit_predict(xy_km)
TESTS = {
    f"{N_ZONES} zones géographiques": (GroupKFold(N_ZONES), zones),
    "Un département jamais vu": (GroupKFold(3), df["departement"].to_numpy()),
}
log("Chaque commune est prédite par un modèle qui n'a vu ni elle, ni sa zone "
    "(ou son département).")

resultats, oof, ecarts = [], {}, {}
for nom_test, (cv, groupes) in TESTS.items():
    for nom, modele in MODELES.items():
        Xm = X[colonnes(nom)]
        pred = np.empty(len(y))
        r2_app, r2_test = [], []
        for app, test in cv.split(Xm, y, groupes):
            m = clone(modele).fit(Xm.iloc[app], y[app])
            pred[test] = m.predict(Xm.iloc[test])
            r2_app.append(r2_score(y[app], m.predict(Xm.iloc[app])))
            r2_test.append(r2_score(y[test], pred[test]))
        sd_vrai, sd_pred = y < SEUIL_SOUS_DENSE, pred < SEUIL_SOUS_DENSE
        resultats.append({"test": nom_test, "modèle": nom,
                          "R²": r2_score(y, pred), "MAE": mean_absolute_error(y, pred),
                          "bon classement sous-dense": (sd_vrai == sd_pred).mean(),
                          "sous-denses trouvées": (sd_vrai & sd_pred).sum() / sd_vrai.sum()})
        if nom_test.startswith(str(N_ZONES)):
            oof[nom] = pred
            ecarts[nom] = (np.mean(r2_app), np.mean(r2_test))

tab = pd.DataFrame(resultats)
for nom_test in TESTS:
    log(f"\n--- {nom_test} ---")
    log(tab[tab["test"] == nom_test].drop(columns="test").set_index("modèle")
        .round(3).to_string())

log("\nSurapprentissage : R² moyen par zone, apprentissage contre test")
ec = pd.DataFrame(ecarts, index=["apprentissage", "test"]).T
ec["écart"] = ec["apprentissage"] - ec["test"]
log(ec.round(3).to_string())
log("Un écart subsiste même pour la Ridge (modèle linéaire, qui ne peut pas apprendre "
    "par cœur) : une partie vient de ce qu'une zone non vue a ses particularités.")

# Le modèle final apporte-t-il vraiment quelque chose par rapport à la 2SFCA seule ?
rng = np.random.default_rng(SEED)
tir = rng.integers(0, len(y), size=(2000, len(y)))
gain = (np.abs(oof["2SFCA seule"] - y) - np.abs(oof[MODELE_FINAL] - y))[tir].mean(axis=1)
log(f"\n{MODELE_FINAL} contre 2SFCA seule : baisse de l'erreur moyenne "
    f"{gain.mean():.3f} (IC 95 % {np.percentile(gain, 2.5):.3f} à "
    f"{np.percentile(gain, 97.5):.3f})")

# =============================================================================
# 5. Modèle final et prédictions
# =============================================================================
titre(f"5. Modèle final : {MODELE_FINAL}, appris sur les 1 220 communes")
final = clone(MODELES[MODELE_FINAL]).fit(X, y)
df["APL_predite"] = final.predict(X)
df["APL_predite_hors_apprentissage"] = oof[MODELE_FINAL]
df["erreur"] = df["APL_predite_hors_apprentissage"] - df["APL_officielle"]
export = df[["COM", "Commune", "departement", "APL_officielle",
             "APL_predite_hors_apprentissage", "APL_predite", "erreur"]].round(3)
export.to_csv(DOSSIER / "apl_predite.csv", sep=";", index=False, encoding="utf-8-sig")
log("apl_predite.csv : « hors apprentissage » = pour juger le modèle ; "
    "« APL_predite » = modèle final, pour les simulations.")

# =============================================================================
# 6. Simulation d'une maison médicale
# =============================================================================
if args.simuler:
    titre("6. Simulation")
    cab_sim, med_sim = CAB.copy(), MED.copy()
    temps_sim = df["duree_route_min"].to_numpy().copy()
    for demande in args.simuler:
        try:
            code, n = demande.split(":")
            n = float(n)
        except ValueError:
            arret(f"--simuler attend CODE:N, reçu « {demande} »")
        code = code.zfill(5)
        if code not in set(df["COM"]):
            arret(f"commune {code} absente de la base")
        i = int(np.flatnonzero(df["COM"].to_numpy() == code)[0])
        cab_sim[i] += n
        med_sim[i] += n
        # le cabinet le plus proche peut désormais être celui de la commune simulée
        temps_sim = np.minimum(temps_sim, TEMPS[:, i])
        log(f"+ {n:g} médecin(s) à {df.loc[i, 'Commune']} ({code})")
    apres = final.predict(construire_variables(cab_sim, temps_sim, med_sim))
    # Méthode « APL officielle + hausse » : le modèle ne sert qu'à estimer la HAUSSE
    # (prédiction après - prédiction avant, avec le même modèle). Son erreur sur le
    # niveau de l'APL est à peu près la même avant et après, elle s'annule dans la
    # différence. Ajouter des médecins ne peut pas baisser l'accès : une hausse
    # négative (bruit de la forêt) est ramenée à 0.
    sim = df[["COM", "Commune", "departement", "pop_totale", "APL_officielle"]].copy()
    sim["APL_modele_avant"] = df["APL_predite"]
    sim["APL_modele_apres"] = apres
    sim["hausse"] = np.clip(sim["APL_modele_apres"] - sim["APL_modele_avant"], 0, None)
    sim["APL_future"] = sim["APL_officielle"] + sim["hausse"]
    sim["sous_dense_avant"] = sim["APL_officielle"] < SEUIL_SOUS_DENSE
    sim["sous_dense_apres"] = sim["APL_future"] < SEUIL_SOUS_DENSE
    sim["sort_de_sous_densite"] = sim["sous_dense_avant"] & ~sim["sous_dense_apres"]
    sim.sort_values("hausse", ascending=False).round(3).to_csv(
        DOSSIER / "simulation_apl.csv", sep=";", index=False, encoding="utf-8-sig")

    touchees = sim[sim["hausse"] > 0.01]
    sorties = sim[sim["sort_de_sous_densite"]]
    pop_sd_avant = sim.loc[sim["sous_dense_avant"], "pop_totale"].sum()
    pop_sd_apres = sim.loc[sim["sous_dense_apres"], "pop_totale"].sum()
    log("APL future = APL officielle (DREES) + hausse estimée par le modèle")
    log(f"Communes dont l'APL monte de plus de 0,01 : {len(touchees)} "
        f"({int(touchees['pop_totale'].sum())} habitants)")
    log(f"Hausse moyenne pondérée par la population : "
        f"{np.average(sim['hausse'], weights=sim['pop_totale']):.3f}")
    log(f"Communes qui sortent de la sous-densité : {len(sorties)} "
        f"({int(sorties['pop_totale'].sum())} habitants)")
    log(f"Habitants en zone sous-dense : {int(pop_sd_avant)} -> {int(pop_sd_apres)}")
    log(sim.nlargest(10, "hausse")[["Commune", "APL_officielle", "hausse", "APL_future"]]
        .round(2).to_string(index=False))
    log("Prudence : le modèle a appris des différences entre communes, pas l'effet "
        "d'ouvertures réelles. La hausse est un ordre de grandeur, utile pour comparer "
        "des emplacements entre eux.")

# =============================================================================
# 7. Graphiques
# =============================================================================
titre("7. Graphiques")
NOMS = list(MODELES)


def enregistrer(fig, nom):
    fig.savefig(DOSSIER / nom, dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    log(f"  {nom}")


# Figure 1 : comparaison des modèles
fig, axes = plt.subplots(1, 2, figsize=(15, 5))
for ax, mesure in zip(axes, ["R²", "MAE"]):
    pos = np.arange(len(TESTS))
    larg = 0.8 / len(NOMS)
    for k, nom in enumerate(NOMS):
        vals = [tab[(tab["test"] == t) & (tab["modèle"] == nom)][mesure].iloc[0] for t in TESTS]
        b = ax.bar(pos + (k - (len(NOMS) - 1) / 2) * larg, vals, larg * 0.92,
                   color=COULEURS[nom], label=nom)
        ax.bar_label(b, fmt="%.2f", fontsize=7, color=GRIS, padding=2)
    ax.set_xticks(pos)
    ax.set_xticklabels(list(TESTS))
    ax.set_ylabel(mesure)
axes[0].set_title("R² (plus haut = mieux)", loc="left")
axes[1].set_title("Erreur moyenne en points d'APL (plus bas = mieux)", loc="left")
axes[0].legend(ncol=3, fontsize=8, loc="lower center", bbox_to_anchor=(1.05, 1.08))
fig.suptitle("Figure 1. Comparaison des modèles sur des communes jamais vues", x=0.01,
             ha="left", y=1.08)
enregistrer(fig, "fig1_comparaison_modeles.png")

# Figure 2 : réel contre prédit (modèle final et 2SFCA seule)
fig, axes = plt.subplots(1, 2, figsize=(11, 5.2), sharex=True, sharey=True)
lim = 8.0
for ax, nom in zip(axes, ["2SFCA seule", MODELE_FINAL]):
    p = oof[nom]
    ax.axhspan(0, SEUIL_SOUS_DENSE, xmax=SEUIL_SOUS_DENSE / lim, color="#f2f2f2", zorder=0)
    ax.scatter(np.minimum(y, lim), np.minimum(p, lim), s=10, alpha=0.55,
               color=COULEURS[nom], linewidths=0)
    ax.plot([0, lim], [0, lim], color="#191919", lw=1, ls="--")
    ax.set_xlim(0, lim)
    ax.set_ylim(0, lim)
    ax.set_aspect("equal")
    ax.set_title(f"{nom}\nR² = {r2_score(y, p):.2f}   erreur moyenne = "
                 f"{mean_absolute_error(y, p):.2f}", loc="left")
    ax.set_xlabel("APL officielle (DREES)")
axes[0].set_ylabel("APL prédite (zone non vue)")
fig.suptitle("Figure 2. APL prédite contre APL officielle (diagonale = parfait, "
             "gris = zone sous-dense). Île-d'Aix (15,4) placée au bord.", x=0.01, ha="left")
enregistrer(fig, "fig2_reel_vs_predit.png")

# Figure 3 : surapprentissage
fig, ax = plt.subplots(figsize=(9, 4.5))
noms_ec = [n for n in NOMS if n != "2SFCA seule"]
pos = np.arange(len(noms_ec))
ax.bar(pos - 0.2, ec.loc[noms_ec, "apprentissage"], 0.38, color="#c2c2c2", label="apprentissage")
ax.bar(pos + 0.2, ec.loc[noms_ec, "test"], 0.38, color=[COULEURS[n] for n in noms_ec],
       label="test (zone non vue)")
for k, n in enumerate(noms_ec):
    ax.text(k, ec.loc[n, "apprentissage"] + 0.02, f"écart {ec.loc[n, 'écart']:.2f}",
            ha="center", fontsize=8, color=GRIS)
ax.set_xticks(pos)
ax.set_xticklabels(noms_ec)
ax.set_ylabel("R² moyen par zone")
ax.set_ylim(0, 1)
ax.legend(loc="upper right")
ax.set_title("Figure 3. Surapprentissage : barre grise haute et barre de couleur basse "
             "= le modèle apprend par cœur", loc="left")
enregistrer(fig, "fig3_surapprentissage.png")

# Figure 4 : carte des erreurs
fig, ax = plt.subplots(figsize=(8.5, 7))
pts = ax.scatter(df["commune_lon"], df["commune_lat"], c=df["erreur"], cmap=DIVERGENTE,
                 norm=TwoSlopeNorm(0, -2, 2), s=12, linewidths=0)
cb = fig.colorbar(pts, ax=ax, shrink=0.6, extend="both")
cb.set_label("APL prédite - officielle (rouge = surestimée)")
ax.set_aspect(1 / np.cos(lat0))
ax.grid(False)
ax.set_title(f"Figure 4. Erreurs du modèle « {MODELE_FINAL} » (zones non vues)", loc="left")
enregistrer(fig, "fig4_carte_erreurs.png")

# Figure 5 : simulation
if args.simuler:
    fig, ax = plt.subplots(figsize=(8.5, 7))
    gain = sim["hausse"]
    cmap = LinearSegmentedColormap.from_list("bleu", ["#efefef", "#84b9f3", "#1757ac"])
    pts = ax.scatter(df["commune_lon"], df["commune_lat"], c=gain, cmap=cmap, s=12,
                     linewidths=0, vmin=0)
    for demande in args.simuler:
        code = demande.split(":")[0].zfill(5)
        r = df[df["COM"] == code].iloc[0]
        ax.scatter(r["commune_lon"], r["commune_lat"], marker="*", s=220, color="#ec4647",
                   edgecolor="white", zorder=3)
        ax.annotate(r["Commune"], (r["commune_lon"], r["commune_lat"]), xytext=(6, 6),
                    textcoords="offset points", fontsize=9)
    cb = fig.colorbar(pts, ax=ax, shrink=0.6)
    cb.set_label("Hausse estimée de l'APL")
    ax.set_aspect(1 / np.cos(lat0))
    ax.grid(False)
    ax.set_title("Figure 5. Effet simulé des nouveaux médecins (étoiles)", loc="left")
    enregistrer(fig, "fig5_simulation.png")

(DOSSIER / "rapport_prediction_apl.txt").write_text("\n".join(_journal), encoding="utf-8")
log("  rapport_prediction_apl.txt")
