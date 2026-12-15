"""
===============================================================================
 BASE UNIQUE DU SCORE MÉDICAL (Charente-Maritime, Creuse, Dordogne)
===============================================================================

Rassemble en un seul fichier, une ligne par commune (1 220 communes) :

  1. APL_medecin_distance_BPE25_recalcule.csv
       population, tranches d'âge, cabinets BPE 2025, distances, coordonnées,
       APL 2024 de la DREES (colonnes « APL aux médecins généralistes ... »)
  2. Indicateur d'APL aux médecins généralistes.xlsx (DREES)
       contrôle que l'APL de la base est bien le millésime 2024, et ajoute
       l'APL 2022 et 2023 pour suivre l'évolution
  3. medecins_generalistes_rpps_commune.csv (sortie de extraire_medecins_rpps.py)
       médecins généralistes de ville par commune (Annuaire santé / RPPS)

Usage
-----
  python scripts/score_medical/construire_base_medicale.py

Sortie
------
  Data/Score_Medical/base_score_medical.csv   (séparateur « ; », UTF-8)

Compatible Python 3.9+ ; dépendances : pandas, openpyxl.
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

DOSSIER = Path(__file__).resolve().parents[2] / "Data" / "Score_Medical"
DETAILS = DOSSIER / "Détails"          # fichiers sources
parser = argparse.ArgumentParser(description="Construit la base unique du score médical")
parser.add_argument("--base", default=DETAILS / "APL_medecin_distance_BPE25_recalcule.csv")
parser.add_argument("--apl", default=DETAILS / "Indicateur d'APL aux médecins généralistes.xlsx")
parser.add_argument("--medecins", default=DETAILS / "medecins_generalistes_rpps_commune.csv")
parser.add_argument("--sortie", default=DOSSIER / "base_score_medical.csv")
args = parser.parse_args()

for chemin in (args.base, args.apl, args.medecins):
    if not Path(chemin).exists():
        sys.exit(f"ERREUR : fichier introuvable : {chemin}")

# 1. Base existante -------------------------------------------------------------
base = pd.read_csv(args.base, sep=";", encoding="utf-8-sig", dtype={"COM": str})
base["COM"] = base["COM"].str.zfill(5)
if base["COM"].duplicated().any():
    sys.exit("ERREUR : codes commune en double dans la base")
print(f"Base : {len(base)} communes, {base.shape[1]} colonnes")


# 2. APL de la DREES --------------------------------------------------------------
def lire_apl(annee):
    """Feuille « APL <année> » : en-tête ligne 9, ligne d'unités juste en dessous."""
    t = pd.read_excel(args.apl, sheet_name=f"APL {annee}", skiprows=8,
                      dtype={"Code commune INSEE": str})
    t = t.iloc[1:]                                   # ligne des unités
    t = t.rename(columns={"Code commune INSEE": "COM", t.columns[2]: f"APL_{annee}"})
    t[f"APL_{annee}"] = pd.to_numeric(t[f"APL_{annee}"])
    return t[["COM", f"APL_{annee}"]].dropna(subset=["COM"])


apl = {annee: lire_apl(annee) for annee in (2022, 2023, 2024)}
controle = base[["COM", "APL aux médecins généralistes"]].merge(apl[2024], on="COM", how="left")
ecart = (controle["APL aux médecins généralistes"] - controle["APL_2024"]).abs()
if controle["APL_2024"].isna().any() or ecart.max() > 1e-6:
    sys.exit(f"ERREUR : l'APL de la base n'est pas l'APL 2024 de la DREES "
             f"({controle['APL_2024'].isna().sum()} manquantes, écart max {ecart.max():.3f})")
print("Contrôle : l'APL de la base est exactement l'APL 2024 de la DREES (1 220 / 1 220)")

for annee in (2022, 2023):
    base = base.merge(apl[annee], on="COM", how="left")
    manquantes = base[f"APL_{annee}"].isna().sum()
    print(f"APL {annee} ajoutée ({manquantes} communes sans valeur)")
base["evolution_APL_2022_2024"] = base["APL aux médecins généralistes"] - base["APL_2022"]

# 3. Médecins RPPS ----------------------------------------------------------------
med = pd.read_csv(args.medecins, sep=";", encoding="utf-8-sig", dtype={"COM": str})
med = med.rename(columns={
    "medecins_personnes": "rpps_medecins_personnes",
    "medecins_etp": "rpps_medecins_etp",
    "medecins_cabinet": "rpps_medecins_cabinet",
    "medecins_centre_sante": "rpps_medecins_centre_sante",
    "etp_cabinet": "rpps_etp_cabinet",
    "etp_centre_sante": "rpps_etp_centre_sante",
}).drop(columns="Commune")
inconnus = med.loc[~med["COM"].isin(base["COM"]) & med["COM"].str[:2].isin(["17", "23", "24"]),
                   "COM"].tolist()
base = base.merge(med, on="COM", how="left")
cols_rpps = [c for c in base.columns if c.startswith("rpps_")]
base[cols_rpps] = base[cols_rpps].fillna(0)
print(f"Médecins RPPS : {base['rpps_etp_cabinet'].sum():.0f} généralistes en cabinet "
      f"(équivalent sites) dans {(base['rpps_etp_cabinet'] > 0).sum()} communes")
if inconnus:
    print(f"  {len(inconnus)} code(s) RPPS absent(s) de la base (commune fusionnée ?) : "
          + ", ".join(inconnus))

# 4. Export ------------------------------------------------------------------------
base.to_csv(args.sortie, sep=";", index=False, encoding="utf-8-sig")
print(f"Base unique écrite : {args.sortie} ({len(base)} communes, {base.shape[1]} colonnes)")
