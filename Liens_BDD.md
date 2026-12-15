# Liens des bases de données — Variables du modèle

> Un ou plusieurs liens par variable. Pour ajouter plusieurs sources sur une même ligne, les séparer par `<br>` (saut de ligne dans la cellule) ou par ` · `.
> Statuts possibles : ✅ Traité (données prêtes dans `Data/`) · 🟢 Trouvé · 🟡 À vérifier · 🔴 Manquant
> Dernière mise à jour : 15/12/2026

> **Recadrage du 15/12/2026.** La liste ci-dessous est la liste de départ. Le score médical final ne repose plus sur ces catégories pondérées : il utilise l'APL officielle 2024 (DREES), les médecins généralistes du RPPS et la population standardisée (voir `README.md`). Les sections A (mortalité), B (morbidité), C (démographie), D (accès aux soins) et E (vulnérabilité sociale) du score médical sont hors périmètre et gardées pour mémoire. Le score d'attractivité utilise les variables listées dans « Utilisation dans le score d'attractivité ».

## A. MORTALITÉ (30%) — 5 variables

| Variable | Lien(s) source | Statut | Notes |
|---|---|---|---|
| Taux de mortalité générale | https://www.data.gouv.fr/datasets/causes-de-deces| ✅ | Décès 2022 par commune (`deces_2022`) dans `Data/Score_medical/diagnostic_besoin_maison_medicale.csv` |
| Taux de mortalité prématurée (<75 ans) | | 🟢 |Calculer à partir du Taux de mortalité générale |
| Surmortalité cardiovasculaire |https://www.insee.fr/fr/statistiques/2012788 | 🟢 | |
| Surmortalité cancers | https://www.insee.fr/fr/statistiques/2012788| 🟢 | |
| Surmortalité respiratoire | https://www.insee.fr/fr/statistiques/2012788| 🟢 | |

## B. MORBIDITÉ (30%)

| Variable | Lien(s) source | Statut | Notes |
|---|---|---|---|
| Prévalence diabète |par département : https://odisse.santepubliquefrance.fr/explore/assets/diabete-prevalence-departement/ <br> https://odisse.santepubliquefrance.fr/explore/assets/diabete-prevalence-france/ <br> https://odisse.santepubliquefrance.fr/explore/assets/diabete-prevalence-region/| 🟢 | premier lien : par département; deuxième lien : pour la france; troisième lien : par région |
| Prévalence hypertension |https://www.data.gouv.fr/datasets/62b31f7b128643f46ea1f848  | 🟢 | |
| Prévalence surpoids/obésité |https://pmc.ncbi.nlm.nih.gov/articles/PMC9918095/<br>https://drees.solidarites-sante.gouv.fr/sources-outils-et-enquetes/enquete-sante-europeenne-ehis-edition-2019<br>https://www.constances.fr | 🟡 | |
| Prévalence BPCO/asthme |  https://www.data.gouv.fr/datasets/62b31f7b128643f46ea1f848| 🟢 | |
| % Population avec au moins 1 maladie chronique | https://www.data.gouv.fr/datasets/personnes-en-affection-de-longue-duree-ald/<br>https://data.ameli.fr/pages/data-pathologies/ |🟢 | |

## C. DÉMOGRAPHIE (20%) — 6 variables

| Variable | Lien(s) source | Statut | Notes |
|---|---|---|---|
| % Population 65+ | | 🟡 | Pas de tranche 65+ exacte : tranches INSEE disponibles 60-74 et 75+ (à approximer) |
| % Population 75+ | https://www.insee.fr/fr/statistiques/8581696 | ✅ | `P22_POP75P` / `P22_POP` dans `Data/Score_medical/diagnostic_besoin_maison_medicale.csv` |
| % Population 85+ | | 🔴 | Absente des tranches INSEE utilisées (75+ maximum) |
| Taux natalité | https://www.insee.fr/fr/statistiques/7673429?sommaire=7673431|🟢 | |
| % Population 15-30 ans | https://www.insee.fr/fr/statistiques/8581696 | ✅ | Tranche INSEE 15-29 ans (`P22_POP1529`) dans `Data/Score_medical/diagnostic_besoin_maison_medicale.csv` |
| % Population 50+ | | 🟡 | Pas de tranche 50+ exacte : tranches INSEE disponibles 45-59, 60-74, 75+ (à approximer) |
| % Population slon l'age| https://www.insee.fr/fr/statistiques/8581696| ✅ | Tranches 0-14, 15-29, 30-44, 45-59, 60-74, 75+ (`P22_POP*`) dans `Data/Score_medical/diagnostic_besoin_maison_medicale.csv` |
## D. ACCÈS AUX SOINS (10%) — 2 variables

| Variable | Lien(s) source | Statut | Notes |
|---|---|---|---|
| Consultations urgence par habitant/an |https://www.data.gouv.fr/datasets/series-longues-corrigees-du-nombre-de-passages-aux-urgences-2017-a-2023-en-france | 🔴 |🟢 |
| Délai moyen attente consultation généraliste |https://drees.solidarites-sante.gouv.fr/publications/etudes-et-resultats/la-moitie-des-rendez-vous-sont-obtenus-en-2-jours-chez-le | 🟢  | Nb:elle contient aussi des donnees concernat les ophtalmologistes|

## E. VULNÉRABILITÉ SOCIALE (7%) — 1 variable

| Variable | Lien(s) source | Statut | Notes |
|---|---|---|---|
| % Population migrants/étrangers | https://www.insee.fr/fr/statistiques/2381759| 🟢 | |

## F. OFFRE — 6 variables

| Variable | Lien(s) source | Statut | Notes |
|---|---|---|---|
| Population totale | https://www.insee.fr/fr/statistiques/8560651 | ✅ | `Population totale 2022` dans `Data/Score_medical/diagnostic_besoin_maison_medicale.csv` |
| Nombre médecins généralistes | https://data.drees.solidarites-sante.gouv.fr/explore/dataset/la-demographie-des-professionnels-de-sante-depuis-2012/information/| ✅ | `nb_generalistes` (BPE, code D265) dans `Data/Score_Attractivite/base_attractivite_communes.csv` |
| Densité médicale (auto-calc) | — | ⚙️ | Calculée : médecins / population |
| Ratio besoin/offre (auto-calc) | — | ⚙️ | Calculée à partir des scores |
| Ratio besoin/offre  |https://defis.data.gouv.fr/datasets/62263314072c63d4d53e0c50 | ✅ | APL médecins généralistes (toutes tranches d'âge) dans `Data/Score_medical/APL_medecin_distance.csv` et `Data/Score_medical/diagnostic_besoin_maison_medicale.csv`. Zone sous-dense si APL < 2,5 |
| Présence centre de santé |https://defis.data.gouv.fr/datasets/67e43007cd5e91b9fdcbc7b3 | 🟢 | Télécharger l'excel établissement |
| Présence pharmacie | https://defis.data.gouv.fr/datasets/67e43007cd5e91b9fdcbc7b3| ✅ | `nb_pharmacies` (BPE, code D307) dans `Data/Score_Attractivite/base_attractivite_communes.csv` |
|nb des centres deja implementes|  https://www.data.gouv.fr/datasets/finess-structures-1?resource_id=e0b99aac-98d0-4626-80bf-a1e95796ea93,https://www.data.gouv.fr/datasets/finess-structures-1?resource_id=7b8218bc-faf9-4660-a8d8-1027e5679f08,https://www.data.gouv.fr/datasets/finess-structures-1?resource_id=cd493959-fb03-41e5-9347-0edd14dfbc22| ✅ | `nb_maisons_sante` et `nb_maisons_medicales_garde` dans `Data/Score_medical/diagnostic_besoin_maison_medicale.csv` |
---

# Score Attractivité — Variables

## A. VIABILITÉ ÉCONOMIQUE (20%) — 4 variables

| Variable | Lien(s) source | Statut | Notes |
|---|---|---|---|
| Budget municipal | https://data.ofgl.fr/ | ✅ | Source utilisée : OFGL 2025, budget principal + annexes. `budget_global`, `budget_global_par_hab` dans `Data/Score_Attractivite/base_attractivite_communes.csv`. 2 communes imputées (Le Mung, Saint-Hilaire-le-Château) |
| Revenu moyen ménage | https://www.insee.fr/fr/statistiques/8984752 ,,,https://www.insee.fr/fr/statistiques/8229323| ✅ | Niveau de vie médian FILOSOFI 2023 (`niveau_vie_median_eur`) dans `Data/Score_Attractivite/base_attractivite_communes.csv`. 93 communes imputées (médiane du département, secret statistique) |
| Taux chômage | https://www.insee.fr/fr/statistiques/4805248| ✅ | Recensement INSEE, chômeurs / actifs 15-64 ans (`taux_chomage_pct`) dans `Data/Score_Attractivite/base_attractivite_communes.csv` |
| Prix logement (EUR/m²) | https://www.data.gouv.fr/fr/datasets/statistiques-dvf/ | ✅ | Source utilisée : Statistiques DVF Etalab (5 ans cumulés, toutes les communes). `prix_m2_maison_median` dans `Data/Score_Attractivite/base_attractivite_communes.csv`. 2 communes imputées |

## C. QUALITÉ DE VIE - ÉQUIPEMENTS (15%) — 6 variables

| Variable | Lien(s) source | Statut | Notes |
|---|---|---|---|
| Nombre écoles primaires, maternelles, collèges, lycées | https://www.data.gouv.fr/datasets/adresse-et-geolocalisation-des-etablissements-denseignement-des-premier-et-second-degres| ✅ | 1 270 établissements ouverts, comptés par type (maternelle, élémentaire, collège, lycée) dans `Data/Score_Attractivite/base_attractivite_communes.csv` |
| Score équipements culturels (cinéma, musée, théâtre, galerie) | https://www.insee.fr/fr/statistiques/8217537 | ✅ | Source utilisée : BPE 2025 (domaine F3, 7 types). `score_culture` dans `Data/Score_Attractivite/base_attractivite_communes.csv`. Les galeries privées ne sont pas dans la BPE |
| Score commerces essentiels (super, boulangerie, boucherie, pharmacie, restaurant) |https://www.insee.fr/fr/statistiques/8217537| ✅ | BPE 2025 : boucherie, boulangerie, épicerie, pharmacie, restaurant, supérette, supermarché. `score_commerces` dans `Data/Score_Attractivite/base_attractivite_communes.csv`. 390 communes sans commerce = 0 |
| Score santé locale (pharmacies, médecins proches) | | ✅ | BPE : médecins et pharmacies pour 10 000 hab. `score_sante_100` dans `Data/Score_Attractivite/base_attractivite_communes.csv` |

## D. ENVIRONNEMENT & LOISIRS (15%) — 5 variables

| Variable | Lien(s) source | Statut | Notes |
|---|---|---|---|
| Distance mer | [Trait de côte Histolitt (SHOM-IGN)](https://www.data.gouv.fr/datasets/shom-ign-trait-de-cote-histolitt-r)<br>[Contours administratifs des communes (Etalab / IGN Admin Express)](https://www.data.gouv.fr/datasets/contours-administratifs) | ✅ | Calculée le 14/12/2026 : trait de côte reconstruit à partir des contours des communes (Histolitt non téléchargeable), distance Lambert-93 du centroïde à la côte Manche/Atlantique, communes littorales à 0 km. `dist_mer_km`, `commune_littorale` dans `Data/Score_Attractivite/base_attractivite_communes.csv` |
| Score loisirs/sports (piscine, foot, tennis, gym, rando, kayak, etc.) | https://equipements.sports.gouv.fr/explore/assets/data-es-equipement/ | ✅ | 7 935 équipements, diversité + volume. `score_sport_100` dans `Data/Score_Attractivite/base_attractivite_communes.csv` |


## E. ACCESSIBILITÉ & MOBILITÉ (12%) — 4 variables

| Variable | Lien(s) source | Statut | Notes |
|---|---|---|---|
| Distance ville importante (réseau professionnel) | | ✅ | Distance à la commune de 25 000 hab. ou plus la plus proche (`dist_ville_25k_km`, `ville_25k_proche`) dans `Data/Score_Attractivite/base_attractivite_communes.csv` |
| Score transport (gare, bus, aéroport) | https://www.data.gouv.fr/datasets/nombre-de-stations-de-transports-en-commun-selon-le-type-de-reseau | ✅ | Arrêts de bus, gares + aéroports à lignes régulières (La Rochelle, Bergerac). `score_transport_100` dans `Data/Score_Attractivite/base_attractivite_communes.csv` |
| Distance hôpital urgent | https://www.insee.fr/fr/statistiques/8217537 | ✅ | BPE, code D106 (urgences). `dist_urgences_km`, `commune_urgences_proche` dans `Data/Score_Attractivite/base_attractivite_communes.csv` |

## F. LOGEMENT & IMMOBILIER (10%) — 2 variables

| Variable | Lien(s) source | Statut | Notes |
|---|---|---|---|
| Disponibilité logements (% en vente/location) |  https://www.data.gouv.fr/datasets/logements-vacants-du-parc-prive-par-commune-departement-region-france-de-2020-a-2026 | ✅ | Taux de logements vacants LOVAC 2026 (`taux_vacance_pct`) dans `Data/Score_Attractivite/base_attractivite_communes.csv`. 754 communes imputées (médiane du département, secret statistique) |

---

## Utilisation dans le score d'attractivité (15/12/2026)

Le script `scripts/score_attractivite/score_attractivite_complet.py` n'utilise que `Data/Score_Attractivite/base_attractivite_communes.csv`. La méthode est détaillée dans le `README.md`.

| Variable (colonne de la base) | Utilisation | Pilier |
|---|---|---|
| Niveau de vie médian (`niveau_vie_median_eur`) | ✅ Dans le score | Économie |
| Taux de chômage (`nb_chomeurs_15_64`, `nb_actifs_15_64`) | ✅ Dans le score (lissé vers la moyenne du département) | Économie |
| Arrêts de bus, gares, aéroport (`nb_arrets_bus`, `nb_gares`, `aeroport`) | ✅ Dans le score (nombre de types présents, 0 à 3) | Accessibilité |
| Distance à une ville de 25 000 hab. (`dist_ville_25k_km`) | ✅ Dans le score | Accessibilité |
| Distance aux urgences (`dist_urgences_km`) | ✅ Dans le score | Accessibilité |
| Distance à la mer, commune littorale (`dist_mer_km`, `commune_littorale`) | ✅ Dans le score | Environnement |
| Écoles par type (`nb_ecole_maternelle`, `nb_ecole_elementaire`, `nb_college`, `nb_lycee`) | ✅ Dans le score (types présents, 0 à 4) | Équipements |
| Santé (`nb_generalistes`, `nb_specialistes`, `nb_pharmacies`) | ✅ Dans le score (types présents, 0 à 3) | Équipements |
| Commerces (`commerce_*` sauf pharmacie) | ✅ Dans le score (types présents, 0 à 6) | Équipements |
| Culture et sport (`culture_diversite`, `sport_diversite`) | ✅ Dans le score | Équipements |
| Prix au m² des maisons (`prix_m2_maison_median`, `nb_ventes_maisons`) | 🔍 Validation seulement (comparaison avec le score) | — |
| Population (`population`) | 🔍 Contrôle du biais de taille | — |
| Budget par habitant (`budget_global_par_hab`) | ❌ Exclu : trop instable dans les petites communes | — |
| Taux de vacance (`taux_vacance_pct`) | ❌ Exclu : imputé pour 754 communes sur 1 220 | — |
| Scores déjà calculés (`score_sante_100`, `score_commerces`, `score_culture`, `score_sport_100`, `score_transport_100`) | ❌ Non utilisés : le script repart des comptes bruts | — |
