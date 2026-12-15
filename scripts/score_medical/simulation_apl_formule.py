"""
===============================================================================
 SIMULATION DE L'APL PAR LA FORMULE (SANS MODÈLE D'APPRENTISSAGE)
 Où placer des maisons médicales en Charente-Maritime, Creuse et Dordogne ?
===============================================================================

Principe
--------
  L'APL de la DREES est une formule : la 2SFCA (« Two-Step Floating Catchment
  Area »). On la recalcule avec les médecins généralistes du RPPS, avant et après
  l'ajout de médecins dans une commune. Aucun apprentissage : rien ne peut
  surapprendre, et chaque chiffre s'explique.

  Étape 1  pour chaque commune j qui a des médecins :
           R_j = médecins_j / population standardisée qui peut l'atteindre
  Étape 2  pour chaque commune i :
           accès_i = somme des R_j des communes j atteignables
  Poids selon le temps de trajet (comme la DREES) :
           1 à moins de 10 min, 2/3 entre 10 et 15 min, 1/3 entre 15 et 20 min
  Unité    accès x activité moyenne d'un médecin = consultations/an/habitant.
           L'activité moyenne est calée UNE fois pour que la moyenne de la
           formule égale la moyenne de l'APL officielle (≈ 4 700 consultations).

  APL future = APL officielle (DREES) + (formule après - formule avant)
  On part de l'APL officielle et on ne prend à la formule que la HAUSSE : les
  écarts entre la formule et la DREES (activité réelle des médecins, distancier
  routier, médecins hors zone) sont les mêmes avant et après.

  Calcul exact et rapide : ajouter n médecins dans la commune c augmente l'accès
  de chaque commune i de  poids(i, c) x n / population_atteignant(c).

Ce que fait le script
---------------------
  1. Contrôle de la formule : comparaison avec l'APL officielle.
  2. --simuler CODE:N   ajoute N médecins dans la commune CODE (répétable).
  3. --meilleurs        cherche, dans chaque département (ou --departement),
                        les meilleurs emplacements pour --nb-maisons maisons de
                        --nb-medecins médecins chacune : la commune qui sort le
                        plus d'habitants de la sous-densité (APL < 2,5), puis
                        la suivante en tenant compte de la première.
  4. Sensibilité : même calcul avec une zone d'attraction de 30 min.

Usage
-----
  python scripts/score_medical/simulation_apl_formule.py --meilleurs
  python scripts/score_medical/simulation_apl_formule.py --meilleurs --pop-min 1000
  python scripts/score_medical/simulation_apl_formule.py --simuler 23025:3 --simuler 24259:3

Sortie principale : output_score/score_apl.csv (--score), pour l'équipe
  visualisation, une ligne par commune : Code commune (INSEE), Commune,
  Département, Score, Rang dans le département.
  Score (0-100) = impact d'une maison de --nb-medecins médecins ouverte DANS la
  commune : habitants qui sortiraient de la sous-densité, 100 = meilleure
  commune des 3 départements. Rang 1 = meilleur emplacement du département.
  Pour afficher N communes par département : filtrer « Rang <= N ».

Détail : output_score/score_apl_detail.csv, avec en plus habitants sortis,
  hausse d'APL x habitants, population, APL 2024, statut, APL 2022, évolution,
  médecins RPPS et, avec --meilleurs ou --simuler : maison_retenue,
  APL_future, statut_futur.

Autres sorties (dossier --sortie, par défaut output_score/simulation_formule)
---------------------------------------------------------------------------
  controle_formule.png            formule contre APL officielle
  simulation_formule.csv          APL officielle, hausse, APL future par commune
  classement_emplacements.csv     chaque commune candidate et son effet
  carte_simulation.png            hausse de l'APL autour des emplacements
  rapport_simulation_formule.txt  tout ce qui est affiché à l'écran

Compatible Python 3.9+ ; dépendances : numpy, pandas, matplotlib.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

MIN_PAR_KM = 1.78                    # km à vol d'oiseau -> minutes de route
SEUIL_SOUS_DENSE = 2.5
PALIERS_DREES = [(10, 1.0), (15, 2 / 3), (20, 1 / 3)]     # (minutes, poids)
PALIERS_30MIN = [(15, 1.0), (22.5, 2 / 3), (30, 1 / 3)]   # test de sensibilité

GRIS = "#666666"
plt.rcParams.update({
    "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e7e7e7", "axes.axisbelow": True,
    "axes.titlesize": 11, "axes.titleweight": "bold", "legend.frameon": False,
    "axes.edgecolor": "#c2c2c2", "xtick.color": GRIS, "ytick.color": GRIS,
    "axes.labelcolor": GRIS,
})

RACINE = Path(__file__).resolve().parents[2]   # dossier IES-Dataviz : marche quel que soit le dossier de lancement
parser = argparse.ArgumentParser(description="Simulation de l'APL par la formule 2SFCA")
parser.add_argument("base", nargs="?", default=str(RACINE / "Data/Score_Medical/base_score_medical.csv"),
                    help="base unique (construire_base_medicale.py)")
parser.add_argument("--simuler", action="append", default=[], metavar="CODE:N",
                    help="ajoute N médecins dans la commune CODE (répétable)")
parser.add_argument("--meilleurs", action="store_true",
                    help="cherche les meilleurs emplacements")
parser.add_argument("--nb-maisons", type=int, default=2)
parser.add_argument("--pop-min", type=float, default=0,
                    help="population minimale d'une commune candidate (ex. 1000 pour "
                         "écarter les petits villages)")
parser.add_argument("--departement", choices=["17", "23", "24", "tous"], default=None,
                    help="département où placer les maisons (défaut : chaque "
                         "département séparément, comme dans la problématique)")
parser.add_argument("--nb-medecins", type=float, default=3,
                    help="médecins par maison médicale (défaut 3)")
parser.add_argument("--sortie", default=str(RACINE / "output_score/simulation_formule"))
parser.add_argument("--score", default=str(RACINE / "output_score/score_apl.csv"),
                    help="CSV unique du score APL par commune")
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
    (DOSSIER / "rapport_simulation_formule.txt").write_text("\n".join(_journal), encoding="utf-8")
    sys.exit(1)


# =============================================================================
# 1. Données
# =============================================================================
titre("1. Données")
if not Path(args.base).exists():
    arret(f"fichier introuvable : {args.base}")
df = pd.read_csv(args.base, sep=";", encoding="utf-8-sig", dtype={"COM": str})
df["COM"] = df["COM"].str.zfill(5)
df = df.rename(columns={"APL aux médecins généralistes": "APL_officielle",
                        "Population standardisée 2022 pour la médecine générale": "pop_std",
                        "Population totale 2022": "pop_totale"})
if "rpps_etp_cabinet" not in df.columns:
    arret("colonne rpps_etp_cabinet absente : lancer d'abord construire_base_medicale.py")
df["medecins"] = df["rpps_etp_cabinet"].fillna(0)
if df["COM"].duplicated().any() or df[["APL_officielle", "pop_std"]].isna().any().any():
    arret("doublons ou valeurs manquantes dans la base")

APL = df["APL_officielle"].to_numpy()
POP_STD = df["pop_std"].to_numpy()
POP = df["pop_totale"].to_numpy()
MED = df["medecins"].to_numpy(dtype=float)
CODES = df["COM"].to_numpy()
log(f"{len(df)} communes, {MED.sum():.0f} médecins généralistes de ville (RPPS, "
    f"cabinets, en équivalent sites) dans {(MED > 0).sum()} communes")
log(f"Habitants en zone sous-dense (APL officielle < {SEUIL_SOUS_DENSE}) : "
    f"{int(POP[APL < SEUIL_SOUS_DENSE].sum())} dans {(APL < SEUIL_SOUS_DENSE).sum()} communes")

lat, lon = np.radians(df["commune_lat"].to_numpy()), np.radians(df["commune_lon"].to_numpy())
a = (np.sin((lat[:, None] - lat[None, :]) / 2) ** 2
     + np.cos(lat[:, None]) * np.cos(lat[None, :]) * np.sin((lon[:, None] - lon[None, :]) / 2) ** 2)
TEMPS = 6371 * 2 * np.arcsin(np.sqrt(a)) * MIN_PAR_KM     # minutes, commune x commune


# =============================================================================
# 2. La formule
# =============================================================================
class Formule:
    """2SFCA à paliers. W[i, j] = poids du trajet entre les communes i et j."""

    def __init__(self, paliers):
        self.W = np.zeros_like(TEMPS)
        for seuil, poids in sorted(paliers, reverse=True):
            self.W[TEMPS <= seuil] = poids
        self.demande = self.W.T @ POP_STD          # population qui atteint chaque commune
        self.activite = 1.0
        self.activite = APL.mean() / self.apl(MED).mean()   # calage unique

    def apl(self, medecins):
        """APL de la formule (consultations/an/hab.) pour un nombre de médecins par commune."""
        return self.W @ (medecins / self.demande) * self.activite

    def hausse(self, c, n):
        """Hausse de l'APL de toutes les communes si on ajoute n médecins dans la commune c."""
        return self.W[:, c] * n / self.demande[c] * self.activite


titre("2. Contrôle de la formule")
F = Formule(PALIERS_DREES)
niveau = F.apl(MED)
r = np.corrcoef(niveau, APL)[0, 1]
log(f"Activité moyenne calée : {F.activite:.0f} consultations par an et par médecin")
log(f"Corrélation formule / APL officielle : {r:.2f}")
log("La formule ne retrouve pas exactement l'APL officielle (vol d'oiseau, activité "
    "moyenne au lieu de l'activité réelle, médecins hors zone, dates différentes). "
    "C'est pourquoi on ne lui prend que la HAUSSE, ajoutée à l'APL officielle.")

fig, ax = plt.subplots(figsize=(6, 5.5))
ax.scatter(np.minimum(APL, 8), np.minimum(niveau, 8), s=9, alpha=0.5, color="#257de0",
           linewidths=0)
ax.plot([0, 8], [0, 8], color="#191919", lw=1, ls="--")
ax.set_xlim(0, 8)
ax.set_ylim(0, 8)
ax.set_aspect("equal")
ax.set_xlabel("APL officielle (DREES)")
ax.set_ylabel("APL recalculée par la formule")
ax.set_title(f"Formule 2SFCA contre APL officielle (r = {r:.2f})", loc="left")
fig.savefig(DOSSIER / "controle_formule.png", dpi=130, bbox_inches="tight", facecolor="white")
plt.close(fig)


# =============================================================================
# 3. Outils de simulation
# =============================================================================
def bilan(apl_future):
    """Habitants et communes qui sortent de la sous-densité."""
    sortie = (APL < SEUIL_SOUS_DENSE) & (apl_future >= SEUIL_SOUS_DENSE)
    return int(POP[sortie].sum()), int(sortie.sum())


def indice(code):
    code = code.zfill(5)
    if code not in set(CODES):
        arret(f"commune {code} absente de la base")
    return int(np.flatnonzero(CODES == code)[0])


def decrire(ajouts, formule, nom_fichier=None):
    """Simule une liste d'ajouts [(indice, n)], affiche et exporte le résultat."""
    h = sum(formule.hausse(c, n) for c, n in ajouts)
    future = APL + h
    habitants, communes = bilan(future)
    sim = df[["COM", "Commune", "departement", "pop_totale", "APL_officielle"]].copy()
    sim["hausse"] = h
    sim["APL_future"] = future
    sim["sort_de_sous_densite"] = (APL < SEUIL_SOUS_DENSE) & (future >= SEUIL_SOUS_DENSE)
    for c, n in ajouts:
        log(f"+ {n:g} médecins à {df.loc[c, 'Commune']} ({CODES[c]})")
    touchees = sim[sim["hausse"] > 0.01]
    log(f"Communes dont l'APL monte de plus de 0,01 : {len(touchees)} "
        f"({int(touchees['pop_totale'].sum())} habitants)")
    log(f"Sortent de la sous-densité : {communes} communes, {habitants} habitants")
    log(f"Habitants en zone sous-dense : {int(POP[APL < SEUIL_SOUS_DENSE].sum())} -> "
        f"{int(POP[future < SEUIL_SOUS_DENSE].sum())}")
    log(sim.nlargest(8, "hausse")[["Commune", "APL_officielle", "hausse", "APL_future"]]
        .round(2).to_string(index=False))
    if nom_fichier:
        sim.sort_values("hausse", ascending=False).round(3).to_csv(
            DOSSIER / nom_fichier, sep=";", index=False, encoding="utf-8-sig")
    return sim


def carte(sim, ajouts, titre_carte):
    fig, ax = plt.subplots(figsize=(8.5, 7))
    cmap = LinearSegmentedColormap.from_list("bleu", ["#efefef", "#84b9f3", "#1757ac"])
    pts = ax.scatter(df["commune_lon"], df["commune_lat"], c=sim["hausse"], cmap=cmap,
                     s=12, linewidths=0, vmin=0)
    sortie = sim["sort_de_sous_densite"].to_numpy()
    ax.scatter(df.loc[sortie, "commune_lon"], df.loc[sortie, "commune_lat"], s=40,
               facecolors="none", edgecolors="#00b894", linewidths=1.5,
               label="sort de la sous-densité")
    for c, _ in ajouts:
        ax.scatter(df.loc[c, "commune_lon"], df.loc[c, "commune_lat"], marker="*", s=240,
                   color="#ec4647", edgecolor="white", zorder=3)
        ax.annotate(df.loc[c, "Commune"], (df.loc[c, "commune_lon"], df.loc[c, "commune_lat"]),
                    xytext=(7, 6), textcoords="offset points", fontsize=9)
    fig.colorbar(pts, ax=ax, shrink=0.6).set_label("Hausse de l'APL (consultations/an/hab.)")
    ax.legend(loc="lower left")
    ax.set_aspect(1 / np.cos(np.radians(df["commune_lat"].mean())))
    ax.grid(False)
    ax.set_title(titre_carte, loc="left")
    fig.savefig(DOSSIER / "carte_simulation.png", dpi=130, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)


# =============================================================================
# 4. Simulation demandée
# =============================================================================
ajouts_carte, sim_carte, titre_carte = None, None, None
if args.simuler:
    titre("3. Simulation demandée")
    ajouts = []
    for demande in args.simuler:
        try:
            code, n = demande.split(":")
            ajouts.append((indice(code), float(n)))
        except ValueError:
            arret(f"--simuler attend CODE:N, reçu « {demande} »")
    sim_carte = decrire(ajouts, F, "simulation_formule.csv")
    ajouts_carte, titre_carte = ajouts, "Effet simulé des nouveaux médecins (étoiles)"
    log("\nSensibilité : même simulation avec une zone d'attraction de 30 min")
    F30 = Formule(PALIERS_30MIN)
    decrire(ajouts, F30)

# =============================================================================
# 5. Meilleurs emplacements
# =============================================================================
if args.meilleurs:
    n = args.nb_medecins
    DEP = df["code_departement"].astype(str).str.zfill(2).to_numpy()

    def classement(formule, deja, candidats):
        """Effet de chaque commune candidate, en plus des maisons déjà placées."""
        base = APL + sum((formule.hausse(c, m) for c, m in deja), np.zeros(len(APL)))
        hab0, com0 = bilan(base)
        lignes = []
        for c in candidats:
            habitants, communes = bilan(base + formule.hausse(c, n))
            lignes.append((c, habitants - hab0, communes - com0,
                           float(np.sum(formule.hausse(c, n) * POP))))
        t = pd.DataFrame(lignes, columns=["i", "habitants_sortis", "communes_sorties",
                                          "hausse_x_habitants"])
        # tri : habitants sortis de la sous-densité, puis hausse totale
        return t.sort_values(["habitants_sortis", "hausse_x_habitants"], ascending=False)

    def choisir(formule, candidats):
        choisis, premier = [], None
        for etape in range(args.nb_maisons):
            t = classement(formule, choisis, candidats)
            if premier is None:
                premier = t
            choisis.append((int(t.iloc[0]["i"]), n))
        return choisis, premier

    assez_grande = POP >= args.pop_min
    if args.pop_min:
        log(f"Communes candidates : au moins {args.pop_min:g} habitants "
            f"({assez_grande.sum()} communes)")
    if args.departement == "tous":
        groupes = {"3 départements": np.flatnonzero(assez_grande)}
    elif args.departement:
        groupes = {args.departement: np.flatnonzero((DEP == args.departement) & assez_grande)}
    else:
        groupes = {d: np.flatnonzero((DEP == d) & assez_grande) for d in ("17", "23", "24")}

    F30 = Formule(PALIERS_30MIN)
    tous_choisis, classements = [], []
    for nom_groupe, candidats in groupes.items():
        libelle = df["departement"].to_numpy()[candidats[0]] if len(groupes) > 1 or \
            args.departement not in (None, "tous") else nom_groupe
        titre(f"Meilleurs emplacements : {libelle}, {args.nb_maisons} maisons de "
              f"{n:g} médecins")
        choisis, premier = choisir(F, candidats)
        tous_choisis += choisis

        top = premier.head(10).copy()
        top.insert(0, "COM", CODES[top["i"]])
        top.insert(1, "Commune", df["Commune"].to_numpy()[top["i"]])
        top.insert(2, "APL_officielle", APL[top["i"]])
        top.insert(3, "habitants_commune", POP[top["i"]].astype(int))
        log("10 meilleurs emplacements pour UNE maison :")
        log(top.drop(columns=["i", "hausse_x_habitants"]).round(2).to_string(index=False))
        out = premier.copy()
        out.insert(0, "COM", CODES[out["i"]])
        out.insert(1, "Commune", df["Commune"].to_numpy()[out["i"]])
        out.insert(2, "departement", libelle)
        classements.append(out.drop(columns="i"))

        log("\nEmplacements retenus (le 2e tient compte du 1er) et bilan :")
        decrire(choisis, F)

        choisis30, _ = choisir(F30, candidats)
        log("Sensibilité, zone d'attraction de 30 min : "
            + ", ".join(f"{df.loc[c, 'Commune']} ({CODES[c]})" for c, _ in choisis30)
            + f" -> {bilan(APL + sum(F30.hausse(c, m) for c, m in choisis30))[0]} "
              "habitants sortis de la sous-densité")

    pd.concat(classements).round(1).to_csv(DOSSIER / "classement_emplacements.csv", sep=";",
                                           index=False, encoding="utf-8-sig")
    if len(groupes) > 1:
        titre("Bilan de toutes les maisons retenues")
    sim_carte = decrire(tous_choisis, F, "simulation_formule.csv")
    ajouts_carte = tous_choisis
    titre_carte = (f"Meilleurs emplacements : {args.nb_maisons} maisons de {n:g} médecins"
                   + (" par département" if len(groupes) > 1 else ""))

if ajouts_carte is not None:
    carte(sim_carte, ajouts_carte, titre_carte)

# =============================================================================
# 6. CSV unique : le score d'impact de chaque commune
# =============================================================================
# Score d'impact = intérêt d'ouvrir une maison de --nb-medecins médecins DANS la
# commune : nombre d'habitants qui sortiraient de la sous-densité (APL officielle
# 2024 + hausse calculée par la formule), ramené sur 0-100 (100 = meilleure commune
# des 3 départements). À égalité (souvent 0), on départage par la hausse totale
# d'APL x habitants : la commune qui améliore le plus l'accès passe devant.
titre("Score d'impact par commune")
n_med = args.nb_medecins
hab_sortis = np.zeros(len(df))
hausse_totale = np.zeros(len(df))
for c in range(len(df)):
    h = F.hausse(c, n_med)
    hab_sortis[c] = bilan(APL + h)[0]
    hausse_totale[c] = float(np.sum(h * POP))

score = pd.DataFrame({
    "COM": CODES,
    "Commune": df["Commune"],
    "departement": df["departement"],
    "score_impact": 100 * hab_sortis / hab_sortis.max(),
    f"habitants_sortis_maison_{n_med:g}_medecins": hab_sortis.astype(int),
    "hausse_apl_x_habitants": hausse_totale,
    "population": POP.round(0).astype(int),
    "APL_2024": APL,
})
score["statut"] = np.where(APL < SEUIL_SOUS_DENSE, "sous-dense", "non sous-dense")
if "APL_2022" in df.columns:
    score["APL_2022"] = df["APL_2022"]
    score["evolution_2022_2024"] = APL - df["APL_2022"].to_numpy()
score["medecins_rpps"] = MED
# rang dans le département : 1 = meilleur emplacement. Rangs uniques, pour que
# « rang <= N » donne exactement N communes.
ordre = score.sort_values(["departement", "score_impact", "hausse_apl_x_habitants"],
                          ascending=[True, False, False])
score["rang_departement"] = (ordre.groupby("departement").cumcount() + 1) \
    .reindex(score.index).astype(int)
if ajouts_carte is not None:
    score["maison_retenue"] = np.isin(np.arange(len(df)), [c for c, _ in ajouts_carte])
    score["APL_future"] = sim_carte["APL_future"].to_numpy()
    score["statut_futur"] = np.where(score["APL_future"] < SEUIL_SOUS_DENSE,
                                     "sous-dense", "non sous-dense")
score = score.sort_values(["departement", "rang_departement"])
chemin_score = Path(args.score)
chemin_score.parent.mkdir(parents=True, exist_ok=True)
# Fichier pour l'équipe visualisation : 5 colonnes. Pour afficher les N meilleurs
# emplacements d'un département : filtrer « Rang dans le département <= N ».
simple = score.rename(columns={"COM": "Code commune (INSEE)", "departement": "Département",
                               "score_impact": "Score",
                               "rang_departement": "Rang dans le département"})
simple = simple[["Code commune (INSEE)", "Commune", "Département", "Score",
                 "Rang dans le département"]].round({"Score": 1})
simple.to_csv(chemin_score, sep=";", index=False, encoding="utf-8-sig")
detail = chemin_score.with_name(chemin_score.stem + "_detail.csv")
score.round(3).to_csv(detail, sep=";", index=False, encoding="utf-8-sig")
log(f"{chemin_score} : {len(simple)} communes (code, nom, département, score, rang)")
log(f"Score 100 = {df.loc[int(np.argmax(hab_sortis)), 'Commune']} "
    f"({int(hab_sortis.max())} habitants sortis de la sous-densité). "
    f"Communes avec un score > 0 : {(hab_sortis > 0).sum()}")
log(f"{detail} : mêmes communes avec toutes les colonnes : " + ", ".join(score.columns))
if not args.simuler and not args.meilleurs:
    log("\nAjoute --meilleurs ou --simuler CODE:N pour ajouter l'APL future au score.")

(DOSSIER / "rapport_simulation_formule.txt").write_text("\n".join(_journal), encoding="utf-8")
log(f"\nRésultats dans {DOSSIER}")
