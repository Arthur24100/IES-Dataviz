"""
===============================================================================
 SCORE D'ATTRACTIVITÉ DES COMMUNES (Charente-Maritime, Creuse, Dordogne)
 Script complet : calcul du score + validation
===============================================================================

Ce script reprend score_attractivite.py et ajoute une validation à chaque étape.
L'ancien modele_score.py (prédiction du score par machine learning) a été retiré :
il ne faisait que réapprendre la formule du score à partir des mêmes données.
Le modèle utile est celui de l'étape 4e, qui prédit le prix au m² pour valider le score.

Déroulé
-------
  Étape 1  Chargement de la base et CONTRÔLE DES DONNÉES D'ENTRÉE
           (colonnes présentes, doublons, valeurs manquantes, bornes, cohérence)
  Étape 2  Préparation des indicateurs (chômage lissé, nombre de types d'équipements)
  Étape 3  Calcul du score composite : 4 piliers à poids égaux -> score 0-100,
           rang global, rang par strate de population, écart à taille égale
  Étape 4  VALIDATION DU SCORE
           4a. Contrôles techniques (bornes, valeurs manquantes)
           4b. Cohérence interne (corrélations entre piliers)
           4c. Robustesse : sensibilité aux poids, à chaque indicateur,
               à la méthode de normalisation
           4d. Biais de taille (lien avec la population)
           4e. Validation EXTERNE : comparaison avec le prix au m² des maisons
  Étape 5  Exports

D'où viennent les données
-------------------------
  Une seule source : base_attractivite_communes.csv (séparateur « ; »),
  une ligne par commune. Rien n'est téléchargé. La provenance de chaque colonne
  (INSEE, BPE, DVF, etc.) est celle de la base fusionnée en amont.

Usage
-----
  python score_attractivite_complet.py [chemin/base_attractivite_communes.csv] [--sortie DOSSIER]

  Sans argument, le script fonctionne d'où qu'on le lance : il lit
  Data/Score_Attractivite/base_attractivite_communes.csv et écrit dans output_score/
  (chemins pris depuis la racine du dépôt, pas depuis le dossier courant).

Sorties (dans le dossier de sortie, par défaut output_score/)
------------------------------------------------------------------
  base_score_attractivite.csv   code commune (INSEE), nom, score (séparateur ;)
  rapport_validation.txt        tout ce qui est affiché à l'écran

Compatible Python 3.9+ ; dépendances : numpy, pandas, scipy, scikit-learn.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import r2_score
from sklearn.model_selection import GroupKFold, KFold, cross_val_predict

SEED = 0            # graine aléatoire : rend tous les résultats reproductibles
K_LISSAGE = 50      # nombre d'actifs « fictifs » pour le lissage du chômage
TOP_N = 20          # taille du top utilisé dans les tests de stabilité
N_TIRAGES = 500     # nombre de jeux de poids tirés au hasard (test de sensibilité)
N_BOOTSTRAP = 1000  # rééchantillonnages pour l'intervalle de confiance

# =============================================================================
# 0. Arguments et journal
# =============================================================================
# Racine du dépôt (scripts/score_attractivite/ -> deux niveaux au-dessus) :
# les chemins par défaut ne dépendent donc pas du dossier d'où l'on lance le script.
RACINE = Path(__file__).resolve().parents[2]

parser = argparse.ArgumentParser(description="Score d'attractivité des communes")
parser.add_argument("base", nargs="?", default=str(RACINE / "Data" / "Score_Attractivite" / "base_attractivite_communes.csv"),
                    help="chemin de base_attractivite_communes.csv")
parser.add_argument("--sortie", default=str(RACINE / "output_score"), help="dossier où écrire les résultats")
args = parser.parse_args()

DOSSIER = Path(args.sortie)
DOSSIER.mkdir(parents=True, exist_ok=True)
_journal = []


def log(texte=""):
    """Affiche une ligne ET la garde pour le rapport de validation."""
    print(texte)
    _journal.append(str(texte))


def titre(texte):
    log("\n" + "=" * 78)
    log(texte)
    log("=" * 78)


def spearman(a, b):
    """Corrélation de rangs de Spearman (compatible avec toutes les versions de scipy)."""
    return spearmanr(a, b)[0]


def recouvrement_top(score_a, score_b, n=TOP_N):
    """Part des communes du top n de score_a qui sont aussi dans le top n de score_b."""
    top_a = set(score_a.nlargest(n).index)
    top_b = set(score_b.nlargest(n).index)
    return len(top_a & top_b) / n


# =============================================================================
# 1. Chargement et contrôle des données d'entrée
# =============================================================================
titre("ÉTAPE 1 - Chargement et contrôle des données d'entrée")

chemin = Path(args.base)
if not chemin.exists():
    sys.exit(f"ERREUR : fichier introuvable : {chemin}")

d = pd.read_csv(chemin, sep=";", dtype={"CODE_COMMUNE": str}, encoding="utf-8-sig")
log(f"Fichier lu : {chemin}  ({len(d)} communes, {d.shape[1]} colonnes)")

# Colonnes utilisées par le script, regroupées par rôle
COLONNES = {
    "identifiants": ["CODE_COMMUNE", "COMMUNE", "DEP"],
    "économie": ["niveau_vie_median_eur", "nb_chomeurs_15_64", "nb_actifs_15_64",
                 "taux_chomage_pct", "population"],
    "accessibilité": ["nb_arrets_bus", "nb_gares", "aeroport",
                      "dist_ville_25k_km", "dist_urgences_km"],
    "environnement": ["dist_mer_km", "commune_littorale"],
    "équipements": ["nb_ecole_maternelle", "nb_ecole_elementaire", "nb_college", "nb_lycee",
                    "nb_generalistes", "nb_specialistes", "nb_pharmacies",
                    "commerce_boucherie", "commerce_boulangerie", "commerce_epicerie",
                    "commerce_restaurant", "commerce_superette", "commerce_supermarche",
                    "culture_diversite", "sport_diversite"],
    "prix (validation)": ["prix_m2_maison_median", "nb_ventes_maisons", "prix_maison_impute"],
}
TOUTES = [c for cols in COLONNES.values() for c in cols]

erreurs, alertes = [], []

# 1a. Colonnes présentes
manquantes = [c for c in TOUTES if c not in d.columns]
if manquantes:
    sys.exit(f"ERREUR : colonnes absentes de la base : {manquantes}")
log(f"[OK] Les {len(TOUTES)} colonnes nécessaires sont présentes")

# 1b. Doublons de code commune
doublons = d["CODE_COMMUNE"].duplicated().sum()
if doublons:
    erreurs.append(f"{doublons} codes commune en double")
else:
    log("[OK] Aucun code commune en double")

# 1c. Valeurs manquantes
na = d[TOUTES].isna().sum()
na = na[na > 0]
if len(na):
    erreurs.append("valeurs manquantes :\n" + na.to_string())
else:
    log("[OK] Aucune valeur manquante dans les colonnes utilisées")

# 1d. Bornes : les comptes et distances ne peuvent pas être négatifs
numeriques = [c for c in TOUTES if c not in ("CODE_COMMUNE", "COMMUNE", "DEP")]
negatifs = (d[numeriques] < 0).sum()
negatifs = negatifs[negatifs > 0]
if len(negatifs):
    erreurs.append("valeurs négatives :\n" + negatifs.to_string())
else:
    log("[OK] Aucune valeur négative")

# 1e. Variables binaires (0 ou 1)
binaires_ok = True
for c in ["commune_littorale", "aeroport", "prix_maison_impute"]:
    hors = (~d[c].isin([0, 1])).sum()
    if hors:
        erreurs.append(f"{c} : {hors} valeurs différentes de 0/1")
        binaires_ok = False
if binaires_ok:
    log("[OK] Variables binaires bien codées en 0/1")

# 1f. Cohérence entre colonnes
if (d["population"] <= 0).any():
    erreurs.append("population nulle ou négative (le log de la population est impossible)")
if (d["nb_actifs_15_64"] <= 0).any():
    erreurs.append("nombre d'actifs nul (taux de chômage impossible à calculer)")
if (d["nb_chomeurs_15_64"] > d["nb_actifs_15_64"]).any():
    erreurs.append("plus de chômeurs que d'actifs dans certaines communes")
if (d["nb_actifs_15_64"] > d["population"]).any():
    alertes.append("plus d'actifs que d'habitants dans "
                   f"{(d['nb_actifs_15_64'] > d['population']).sum()} commune(s)")
if not d["taux_chomage_pct"].between(0, 100).all():
    erreurs.append("taux_chomage_pct hors de [0, 100]")
ecart_taux = (100 * d["nb_chomeurs_15_64"] / d["nb_actifs_15_64"] - d["taux_chomage_pct"]).abs()
if (ecart_taux > 1).any():
    alertes.append(f"taux_chomage_pct différent de chômeurs/actifs de plus d'1 point "
                   f"dans {(ecart_taux > 1).sum()} commune(s)")

# 1g. Départements attendus
deps = sorted(d["DEP"].astype(str).unique())
log(f"[INFO] Départements : {', '.join(deps)} | communes par département : "
    + ", ".join(f"{k}={v}" for k, v in d["DEP"].value_counts().sort_index().items()))
if set(deps) != {"17", "23", "24"}:
    alertes.append(f"départements inattendus : {deps} (attendu : 17, 23, 24)")

# 1h. Prix fiables disponibles pour la validation externe
fiable = (d["nb_ventes_maisons"] >= 5) & (d["prix_maison_impute"] == 0) \
         & (d["prix_m2_maison_median"] > 0)
log(f"[INFO] Prix au m² fiables (>= 5 ventes, non imputés) : {fiable.sum()} communes "
    f"sur {len(d)} ({fiable.mean():.0%})")
if fiable.sum() < 100:
    alertes.append("moins de 100 prix fiables : la validation externe sera peu fiable")

for a in alertes:
    log(f"[ALERTE] {a}")
if erreurs:
    for e in erreurs:
        log(f"[ERREUR] {e}")
    sys.exit("\nArrêt : corrige la base avant de calculer le score.")
log("=> Données d'entrée valides")

# =============================================================================
# 2. Préparation des indicateurs
# =============================================================================
titre("ÉTAPE 2 - Préparation des indicateurs")

# Chômage lissé : dans une commune de 30 actifs, un seul chômeur fait varier le
# taux de 3 points. On « tire » donc le taux vers la moyenne du département,
# d'autant plus que la commune a peu d'actifs :
#   taux lissé = (chômeurs + K x taux_dép) / (actifs + K)
# Avec K = 50, une commune de 50 actifs compte pour moitié, une de 5 000 presque seule.
taux_dep = d["DEP"].map(d.groupby("DEP")["nb_chomeurs_15_64"].sum()
                        / d.groupby("DEP")["nb_actifs_15_64"].sum())
d["chomage_lisse"] = 100 * (d["nb_chomeurs_15_64"] + K_LISSAGE * taux_dep) \
                     / (d["nb_actifs_15_64"] + K_LISSAGE)
log(f"Chômage lissé (K = {K_LISSAGE}) : écart-type {d['taux_chomage_pct'].std():.1f} pts "
    f"(brut) -> {d['chomage_lisse'].std():.1f} pts (lissé)")


# Correction du biais de taille : on mesure la VARIÉTÉ de l'offre, pas le NOMBRE.
# Compter les équipements avantage les grandes villes ; les rapporter à la population
# avantage les très petites communes (1 équipement pour 100 habitants).
# On compte donc le nombre de TYPES d'équipements présents (au moins 1).
def nb_types(colonnes):
    return (d[colonnes] > 0).sum(axis=1)


d["types_ecoles"] = nb_types(["nb_ecole_maternelle", "nb_ecole_elementaire", "nb_college", "nb_lycee"])
d["types_sante"] = nb_types(["nb_generalistes", "nb_specialistes", "nb_pharmacies"])
d["types_commerces"] = nb_types(["commerce_boucherie", "commerce_boulangerie", "commerce_epicerie",
                                 "commerce_restaurant", "commerce_superette", "commerce_supermarche"])
d["types_transport"] = nb_types(["nb_arrets_bus", "nb_gares", "aeroport"])
log("Types d'équipements calculés : écoles (0-4), santé (0-3), commerces (0-6), transport (0-3)")

# Indicateurs retenus par pilier : (colonne, sens). +1 = plus c'est haut, mieux c'est.
# Exclus volontairement : budget par habitant (trop instable dans les petites
# communes) et taux de vacance (imputé pour environ 62 % des communes).
PILIERS = {
    "economie": [("niveau_vie_median_eur", +1), ("chomage_lisse", -1)],
    "accessibilite": [("types_transport", +1), ("dist_ville_25k_km", -1),
                      ("dist_urgences_km", -1)],
    "environnement": [("dist_mer_km", -1), ("commune_littorale", +1)],
    "equipements": [("types_sante", +1), ("types_commerces", +1), ("types_ecoles", +1),
                    ("culture_diversite", +1), ("sport_diversite", +1)],
}
INDICATEURS = [c for ind in PILIERS.values() for c, _ in ind]
COLS_PILIERS = [f"score_{p}" for p in PILIERS]

# Indicateurs constants (inutiles : ils ne départagent personne)
constants = [c for c in INDICATEURS if d[c].nunique() <= 1]
if constants:
    log(f"[ALERTE] Indicateurs constants (sans effet sur le score) : {constants}")


# =============================================================================
# 3. Calcul du score composite
# =============================================================================
titre("ÉTAPE 3 - Calcul du score composite")


def percentile(serie, sens):
    """Normalisation par rangs sur 0-100 : robuste aux valeurs extrêmes.
    La meilleure commune vaut 100, la moins bonne 0, les ex aequo ont le même rang."""
    r = (serie * sens).rank(pct=True, method="average")
    etendue = r.max() - r.min()
    if etendue == 0:                       # indicateur constant
        return pd.Series(50.0, index=serie.index)
    return 100 * (r - r.min()) / etendue


def minmax(serie, sens):
    """Normalisation min-max classique (utilisée seulement pour le test de robustesse)."""
    v = serie * sens
    etendue = v.max() - v.min()
    if etendue == 0:
        return pd.Series(50.0, index=serie.index)
    return 100 * (v - v.min()) / etendue


def calculer_score(df, piliers, poids=None, normalisation=percentile):
    """Calcule les scores par pilier puis le score global.
    poids : dict pilier -> poids (somme = 1). Par défaut, poids égaux."""
    sc = pd.DataFrame(index=df.index)
    for p, ind in piliers.items():
        sc[p] = np.mean([normalisation(df[c], s) for c, s in ind], axis=0)
    if poids is None:
        poids = {p: 1 / len(piliers) for p in piliers}
    glob = sum(sc[p] * w for p, w in poids.items())
    return sc, glob


scores_piliers, d["score_global"] = calculer_score(d, PILIERS)
for p in PILIERS:
    d[f"score_{p}"] = scores_piliers[p]
d["rang"] = d["score_global"].rank(ascending=False, method="min").astype(int)
log("4 piliers à 25 % chacun : économie, accessibilité, environnement, équipements")

# Comparaison à taille égale
# a) Rang à l'intérieur de chaque strate de population
d["strate"] = pd.cut(d["population"], bins=[0, 500, 2000, 10000, np.inf],
                     labels=["< 500 hab.", "500 - 2 000 hab.", "2 000 - 10 000 hab.", "> 10 000 hab."])
d["rang_strate"] = d.groupby("strate", observed=True)["score_global"] \
                    .rank(ascending=False, method="min").astype(int)

# b) Écart à taille égale : score de la commune moins le score « attendu » pour sa
#    population (droite de régression du score sur log(population)).
#    > 0 : mieux que les communes de même taille ; < 0 : moins bien.
logpop = np.log(d["population"])
pente, constante = np.polyfit(logpop, d["score_global"], 1)
d["ecart_taille"] = d["score_global"] - (constante + pente * logpop)

log(f"Score global : moyenne {d['score_global'].mean():.1f}, "
    f"min {d['score_global'].min():.1f}, max {d['score_global'].max():.1f}")
log("Communes par strate : " + ", ".join(
    f"{k} = {v}" for k, v in d["strate"].value_counts(sort=False).items()))

# =============================================================================
# 4. Validation du score
# =============================================================================
titre("ÉTAPE 4 - Validation du score")

# --- 4a. Contrôles techniques -----------------------------------------------
log("\n4a. Contrôles techniques")
for c in COLS_PILIERS + ["score_global"]:
    assert d[c].notna().all(), f"{c} contient des valeurs manquantes"
    assert d[c].between(0, 100).all(), f"{c} sort de l'intervalle [0, 100]"
assert d["rang"].min() == 1 and d["rang"].max() <= len(d)
log("[OK] Scores sans valeur manquante et compris entre 0 et 100, rangs cohérents")
log(f"[INFO] Ex aequo : {len(d) - d['score_global'].round(6).nunique()} commune(s) "
    "partagent un score avec une autre")

# --- 4b. Cohérence interne ---------------------------------------------------
# Des piliers trop corrélés mesureraient la même chose deux fois (double compte).
# Des piliers indépendants apportent chacun une information différente.
log("\n4b. Cohérence interne : corrélations (Spearman) entre piliers")
corr = d[COLS_PILIERS + ["score_global"]].corr(method="spearman")
corr.index = corr.columns = [c.replace("score_", "") for c in corr.columns]
log(corr.round(2).to_string())
paires_fortes = [(a, b, corr.loc[a, b]) for i, a in enumerate(PILIERS)
                 for b in list(PILIERS)[i + 1:] if abs(corr.loc[a, b]) > 0.7]
if paires_fortes:
    for a, b, r in paires_fortes:
        log(f"[ALERTE] {a} et {b} très corrélés (rho = {r:.2f}) : risque de double compte")
else:
    log("[OK] Aucune paire de piliers corrélée à plus de 0,7 : pas de double compte")

# Contribution réelle de chaque pilier : poids égaux ne veut pas dire influence égale.
# Un pilier très dispersé pèse plus qu'un pilier qui varie peu.
log("\nInfluence réelle de chaque pilier sur le classement :")
for p in PILIERS:
    autres = {q: 1 / 3 for q in PILIERS if q != p}
    _, sans_p = calculer_score(d, PILIERS, poids=autres)
    log(f"  sans {p:14s} : corrélation avec le classement de base = "
        f"{spearman(sans_p, d['score_global']):.2f} | top {TOP_N} conservé à "
        f"{recouvrement_top(sans_p, d['score_global']):.0%}")

# --- 4c. Robustesse ----------------------------------------------------------
# Un bon indice ne doit pas changer du tout au tout si on modifie un peu les choix
# arbitraires (poids, indicateurs, normalisation).
log("\n4c. Robustesse du classement")

# Sensibilité aux poids : on tire N_TIRAGES jeux de poids au hasard autour de 25 %
# (loi de Dirichlet, chaque poids varie environ entre 10 % et 45 %).
rng = np.random.default_rng(SEED)
tirages = rng.dirichlet(np.full(len(PILIERS), 5.0), size=N_TIRAGES)
rhos, tops, rangs_simules = [], [], []
for w in tirages:
    glob = (scores_piliers[list(PILIERS)] * w).sum(axis=1)
    rhos.append(spearman(glob, d["score_global"]))
    tops.append(recouvrement_top(glob, d["score_global"]))
    rangs_simules.append(glob.rank(ascending=False, method="min").values)
rangs_simules = np.array(rangs_simules)
log(f"Poids aléatoires ({N_TIRAGES} tirages, poids entre "
    f"{np.percentile(tirages, 5):.0%} et {np.percentile(tirages, 95):.0%}) :")
log(f"  corrélation avec le classement de base : médiane {np.median(rhos):.3f}, "
    f"pire cas {np.min(rhos):.3f}")
log(f"  top {TOP_N} conservé : en médiane {np.median(tops):.0%}, au pire {np.min(tops):.0%}")

# Intervalle de rang de chaque commune (5e - 95e percentile des rangs simulés).
# Il montre jusqu'où le rang d'une commune dépend des poids choisis.
d["rang_min_90"] = np.percentile(rangs_simules, 5, axis=0).round().astype(int)
d["rang_max_90"] = np.percentile(rangs_simules, 95, axis=0).round().astype(int)
largeur = d["rang_max_90"] - d["rang_min_90"]
log(f"  largeur médiane de l'intervalle de rang à 90 % : {largeur.median():.0f} places "
    f"(sur {len(d)} communes)")

# Sensibilité à chaque indicateur : on retire un indicateur à la fois
log("\nRetrait d'un indicateur à la fois :")
for p, ind in PILIERS.items():
    if len(ind) < 2:
        continue
    for c, _ in ind:
        reduit = {q: [x for x in i if not (q == p and x[0] == c)] for q, i in PILIERS.items()}
        _, glob = calculer_score(d, reduit)
        log(f"  sans {c:22s} : rho = {spearman(glob, d['score_global']):.3f} | "
            f"top {TOP_N} conservé à {recouvrement_top(glob, d['score_global']):.0%}")

# Sensibilité à la normalisation : percentiles (choix retenu) vs min-max
_, glob_minmax = calculer_score(d, PILIERS, normalisation=minmax)
log(f"\nNormalisation min-max au lieu des percentiles : rho = "
    f"{spearman(glob_minmax, d['score_global']):.3f} | top {TOP_N} conservé à "
    f"{recouvrement_top(glob_minmax, d['score_global']):.0%}")
log("  (lecture : rho > 0,9 = classement robuste ; < 0,8 = classement fragile)")

# --- 4d. Biais de taille -----------------------------------------------------
log("\n4d. Lien avec la population (Spearman). Proche de 0 = pas de biais de taille")
for c in COLS_PILIERS + ["score_global", "ecart_taille"]:
    log(f"  {c:22s} {spearman(d[c], d['population']):+.2f}")
log("  (l'écart à taille égale doit être proche de 0 : c'est le but de cette colonne)")

# --- 4e. Validation externe par le prix au m² --------------------------------
# Idée : si une commune est attractive, les gens sont prêts à y payer plus cher.
# Le prix au m² des maisons est une mesure indépendante du score (il n'entre pas
# dans son calcul). On ne garde que les prix fiables (>= 5 ventes, non imputés).
log("\n4e. Validation externe : score vs prix au m² des maisons")
y_prix = np.log(d.loc[fiable, "prix_m2_maison_median"])
sc_f = d.loc[fiable, "score_global"]

rho = spearman(sc_f, y_prix)
# Intervalle de confiance à 95 % par bootstrap (on rééchantillonne les communes)
boot = []
idx = np.arange(len(sc_f))
for _ in range(N_BOOTSTRAP):
    s = rng.choice(idx, size=len(idx), replace=True)
    boot.append(spearman(sc_f.values[s], y_prix.values[s]))
ic_bas, ic_haut = np.percentile(boot, [2.5, 97.5])
log(f"Corrélation score / prix (toutes communes fiables, n = {fiable.sum()}) : "
    f"rho = {rho:.2f}  [IC 95 % : {ic_bas:.2f} ; {ic_haut:.2f}]")

# Le prix varie beaucoup d'un département à l'autre (littoral de Charente-Maritime) :
# on vérifie que le lien existe AUSSI à l'intérieur de chaque département.
log("Par département (le lien doit tenir aussi à l'intérieur de chaque département) :")
for dep, g in d[fiable].groupby("DEP"):
    log(f"  {dep} : rho = {spearman(g['score_global'], np.log(g['prix_m2_maison_median'])):.2f}"
        f"  (n = {len(g)})")

log("Par pilier :")
for c in COLS_PILIERS:
    log(f"  {c:22s} rho = {spearman(d.loc[fiable, c], y_prix):+.2f}")

# Le score fait-il mieux que la seule population ? (sinon, il ne servirait à rien)
rho_pop = spearman(d.loc[fiable, "population"], y_prix)
log(f"Pour comparaison, population seule / prix : rho = {rho_pop:.2f}")
log(f"Le score explique mieux le prix que la population seule : "
    f"{'OUI' if abs(rho) > abs(rho_pop) else 'NON'}")

# Modèle de prix : une forêt aléatoire prédit le log du prix à partir des mêmes
# indicateurs que le score. Elle dit quelle part du prix ces indicateurs expliquent
# et quels piliers comptent le plus pour le marché immobilier.
rf_prix = RandomForestRegressor(n_estimators=500, min_samples_leaf=5,
                                random_state=SEED, n_jobs=-1)
Xp = d.loc[fiable, INDICATEURS]
groupes = d.loc[fiable, "DEP"]
pred_cv = cross_val_predict(rf_prix, Xp, y_prix, cv=KFold(5, shuffle=True, random_state=SEED))
pred_dep = cross_val_predict(rf_prix, Xp, y_prix, cv=GroupKFold(n_splits=groupes.nunique()),
                             groups=groupes)
err = np.median(np.abs(np.exp(pred_cv) / np.exp(y_prix) - 1))
log(f"\nModèle de prix (forêt aléatoire sur les {len(INDICATEURS)} indicateurs du score) :")
log(f"  validation croisée aléatoire (5 plis)   : R² = {r2_score(y_prix, pred_cv):.2f}, "
    f"erreur médiane sur le prix = {err:.0%}")
log(f"  validation par département (1 dép. caché) : R² = {r2_score(y_prix, pred_dep):.2f}")
log("  (le test par département est plus exigeant : il prédit un département entier "
    "sans l'avoir vu)")

rf_prix.fit(Xp, y_prix)
imp = permutation_importance(rf_prix, Xp, y_prix, n_repeats=10, random_state=SEED, n_jobs=-1)
imp_var = pd.Series(imp.importances_mean.clip(min=0), index=INDICATEURS)
poids_prix = pd.Series({p: imp_var[[c for c, _ in ind]].sum() for p, ind in PILIERS.items()})
log("  part de chaque pilier dans l'explication du prix :")
for p, v in (poids_prix / poids_prix.sum()).sort_values(ascending=False).items():
    log(f"    {p:14s} {v:5.0%}")
log("  (information seulement : le score garde des poids égaux, car le prix reflète "
    "surtout la proximité de la mer)")

# =============================================================================
# 5. Exports
# =============================================================================
titre("ÉTAPE 5 - Exports")

# Fichier final : uniquement le code commune, le nom et le score, du meilleur au moins bon.

sortie_score = pd.DataFrame({
    "Code commune (INSEE)": d["CODE_COMMUNE"],
    "Commune": d["COMMUNE"],
    "Score": d["score_global"].round(1),
}).sort_values("Score", ascending=False)
f1 = DOSSIER / "base_score_attractivite.csv"
sortie_score.to_csv(f1, sep=";", index=False, encoding="utf-8-sig")

# Contrôle des fichiers écrits : relecture et comparaison
relu = pd.read_csv(f1, sep=";", dtype={"Code commune (INSEE)": str}, encoding="utf-8-sig")
assert len(relu) == len(d) and relu["Code commune (INSEE)"].is_unique, "export du score incomplet"
log(f"[OK] {f1} ({len(sortie_score)} communes)")

log("\nTop 10 :")
log(sortie_score.head(10).to_string(index=False))

f2 = DOSSIER / "rapport_validation.txt"
f2.write_text("\n".join(_journal) + "\n", encoding="utf-8")
print(f"\nRapport de validation écrit : {f2}")
