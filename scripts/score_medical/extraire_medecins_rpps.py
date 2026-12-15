"""
===============================================================================
 NOMBRE DE MÉDECINS GÉNÉRALISTES DE VILLE PAR COMMUNE (Annuaire santé / RPPS)
===============================================================================

Lit l'extraction en libre accès de l'Annuaire santé (fichier
PS_LibreAcces_Personne_activite_*.txt, séparateur « | ») et compte, par code
commune INSEE, les médecins généralistes qui exercent en ville, c'est-à-dire
le périmètre proche de celui de l'APL de la DREES :

  - profession 10 (médecin)
  - savoir-faire de médecine générale : SM53 (spécialiste en médecine générale),
    SM26 (qualifié en médecine générale), SM54 (médecine générale)
  - lieu d'exercice en ville : cabinet individuel (SA07), cabinet de groupe
    (SA08), société d'exercice (SA09) ou centre de santé (SA05)

Sont exclus : hôpitaux, EHPAD, PMI, médecine du travail, téléconsultation,
régulation, et les lignes sans lieu d'exercice.

Un médecin qui exerce sur plusieurs sites compte pour 1/k sur chacun de ses k
sites (« medecins_etp »), et pour 1 dans chaque commune où il exerce
(« medecins_personnes »). « etp_cabinet » et « etp_centre_sante » répartissent
aussi chaque médecin entre ses sites (1/k par site), selon le type de site.

Attention : quelques centres de santé « siège » déclarent des dizaines de
médecins dans une petite commune (Ajain : 57, Bellegarde-en-Marche : 72). Ce
sont des structures départementales à sites multiples : il vaut mieux utiliser
etp_cabinet seul, ou traiter ces centres à part.

Usage
-----
  python scripts/score_medical/extraire_medecins_rpps.py

Sans argument, lit le fichier PS_LibreAcces_Personne_activite_*.txt le plus
récent dans Data/Score_Medical/Détails/ps-libreacces-*/ et écrit
Data/Score_Medical/Détails/medecins_generalistes_rpps_commune.csv.

Sortie : une ligne par commune de Charente-Maritime, Creuse et Dordogne ayant
au moins un généraliste de ville, séparateur « ; ».
"""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

DEPARTEMENTS = {"17", "23", "24"}   # zone d'étude du projet
SAVOIR_FAIRE_MG = {"SM53", "SM26", "SM54"}
SECTEURS_VILLE = {"SA07": "cabinet", "SA08": "cabinet", "SA09": "cabinet",
                  "SA05": "centre_sante"}

DOSSIER = Path(__file__).resolve().parents[2] / "Data" / "Score_Medical" / "Détails"
parser = argparse.ArgumentParser()
parser.add_argument("fichier", nargs="?", default=None,
                    help="PS_LibreAcces_Personne_activite_*.txt (par défaut : le plus récent "
                         "dans Data/Score_Medical/Détails/ps-libreacces-*/)")
parser.add_argument("--sortie", default=str(DOSSIER / "medecins_generalistes_rpps_commune.csv"))
args = parser.parse_args()
if args.fichier is None:
    trouves = sorted(DOSSIER.glob("ps-libreacces-*/PS_LibreAcces_Personne_activite_*.txt"))
    if not trouves:
        raise SystemExit("ERREUR : aucun fichier PS_LibreAcces_Personne_activite_*.txt dans "
                         f"{DOSSIER}/ps-libreacces-*/ (voir README pour le télécharger)")
    args.fichier = str(trouves[-1])

# 1re passe : sites de ville de chaque médecin généraliste (toute la France,
# pour bien compter les médecins qui ont aussi un cabinet hors zone)
sites = defaultdict(set)          # identifiant -> {(commune, type, libellé)}
with open(args.fichier, encoding="utf-8", newline="") as f:
    lecteur = csv.reader(f, delimiter="|", quoting=csv.QUOTE_NONE)
    entete = next(lecteur)
    col = {nom: i for i, nom in enumerate(entete)}
    i_id, i_prof = col["Identifiant PP"], col["Code profession"]
    i_sf, i_sect = col["Code savoir-faire"], col["Code secteur d'activité"]
    i_com, i_lib = col["Code commune (coord. structure)"], col["Libellé commune (coord. structure)"]
    for ligne in lecteur:
        if len(ligne) < len(entete) or ligne[i_prof] != "10":
            continue
        if ligne[i_sf] not in SAVOIR_FAIRE_MG or ligne[i_sect] not in SECTEURS_VILLE:
            continue
        com = ligne[i_com].strip()
        if not com:
            continue
        sites[ligne[i_id]].add((com, SECTEURS_VILLE[ligne[i_sect]], ligne[i_lib].strip()))

# 2e passe : agrégation par commune
compte = defaultdict(lambda: {"Commune": "", "medecins_personnes": 0, "medecins_etp": 0.0,
                              "medecins_cabinet": 0, "medecins_centre_sante": 0,
                              "etp_cabinet": 0.0, "etp_centre_sante": 0.0})
for liste in sites.values():
    communes = {c for c, _, _ in liste}
    for com, type_site, libelle in liste:
        if com[:2] not in DEPARTEMENTS:
            continue
        ligne = compte[com]
        ligne["Commune"] = libelle
        ligne[f"medecins_{type_site}"] += 1
        ligne[f"etp_{type_site}"] += 1 / len(liste)
    for com in communes:
        if com[:2] in DEPARTEMENTS:
            compte[com]["medecins_personnes"] += 1
            compte[com]["medecins_etp"] += 1 / len(communes)

sortie = Path(args.sortie)
with open(sortie, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["COM", "Commune", "medecins_personnes", "medecins_etp",
                "medecins_cabinet", "medecins_centre_sante", "etp_cabinet", "etp_centre_sante"])
    for com in sorted(compte):
        c = compte[com]
        w.writerow([com, c["Commune"], c["medecins_personnes"], round(c["medecins_etp"], 3),
                    c["medecins_cabinet"], c["medecins_centre_sante"],
                    round(c["etp_cabinet"], 3), round(c["etp_centre_sante"], 3)])

total = sum(c["medecins_etp"] for c in compte.values())
print(f"{len(sites)} généralistes de ville en France")
print(f"{len(compte)} communes avec au moins un généraliste dans les 3 départements")
print(f"Médecins (équivalent sites) dans la zone d'étude (17, 23, 24) : {total:.0f}")
print(f"Fichier écrit : {sortie}")
