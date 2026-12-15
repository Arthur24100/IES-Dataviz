# Suivi de projet — Projet IES DataViz

> Document de suivi : comptes-rendus de réunion + avancement individuel des membres.
> Dernière mise à jour : 15/12/2026

## Informations générales

| Champ | Détail |
|---|---|
| Nom du projet | Projet IES — DataViz |
| Problématique | Où un conseiller régional doit-il placer 2 maisons médicales dans son département pour avoir le plus grand impact sur l'accès aux soins ? |
| Périmètre | 1 220 communes : Charente-Maritime (17, 462 communes), Creuse (23, 255), Dordogne (24, 503) |
| Livrables | Deux cartes séparées des 3 départements : score médical et score d'attractivité (0 à 100 par commune). Pas de score combiné, pas de projection dans le futur |
| Clé de jointure | Code INSEE de la commune (ex. La Rochelle = 17300, à ne pas confondre avec le code postal 17000) |
| Dépôt | Dossier `IES-Dataviz` (GitHub) — sources dans `Liens_BDD.md`, données dans `Data/` |

## Équipe

| Membre | Rôle | Contact |
|---|---|---|
| Arthur | Gestion de projet | |
| Sarah | Pré-traitement | |
| Russel | Visualisation | |
| Roua | Modèle | |
| Ghada | Modèle | |

## Sommaire des réunions

| # | Date | Sujet principal | Compte-rendu |
|---|---|---|---|
| 1 | 22/09/2026 | Cours 2 — Mise au point du sujet | [Aller au CR](#reunion-1) |
| 2 | 13/10/2026 | Cours 3 — Recherche des bases de données | [Aller au CR](#reunion-2) |
| 3 | 21/10/2026 | Pré-traitement du mini-projet | [Aller au CR](#reunion-3) |
| 4 | 13/11/2026 | Scores d'équipements et données communales | [Aller au CR](#reunion-4) |
| 5 | 14/12/2026 | Base attractivité consolidée, distance à la mer, diagnostic médical | [Aller au CR](#reunion-5) |
| — | 15/12/2026 | Mise à jour : score d'attractivité calculé et validé | [Aller au point](#maj-2026-12-15) |
| — | 15/12/2026 | Mise à jour : score médical calculé (formule APL de la DREES) | [Aller au point](#maj-2026-12-15-medical) |
| — | 15/12/2026 | Recadrage de la problématique : deux cartes, situation actuelle | [Aller au point](#maj-2026-12-15-recadrage) |

---

## Comptes-rendus de réunion

### Réunion 1 — 22/09/2026 {#reunion-1}

#### Points discutés
- Optimisation spatiale prédictive pour santé publique départementale  
    Où un conseiller régional doit-il placer 2 maisons médicales dans son département pour avoir le plus grand impact sanitaire ?

#### Décisions prises
- Choix de 3 départements de Nouvelle-aquitaine

- Faire deux models pour prédire deux score par ville:
    - Score Medicale
        Suivant plusieurs entrées faire un score par ville pour en déduire un score sur 100, les entrés possible sont les suivante :
        Variables d'entrée (catégories) :

            A. MORTALITÉ (30%) - 5 variables
                Taux de mortalité générale
                Taux de mortalité prématurée (<75 ans)
                Surmortalité cardiovasculaire
                Surmortalité cancers
                Surmortalité respiratoire
            B. MORBIDITÉ (30%) 
                Prévalence diabète
                Prévalence hypertension
                Prévalence surpoids/obésité
                Prévalence BPCO/asthme
                % Population avec au moins 1 maladie chronique
            C. DÉMOGRAPHIE (20%) - 6 variables
                % Population 65+
                % Population 75+
                % Population 85+
                Taux natalité
                % Population 15-30 ans
                % Population 50+
            D. ACCÈS AUX SOINS (10%) - 2 variables
                Consultations urgence par habitant/an
                Délai moyen attente consultation généraliste
            E. VULNÉRABILITÉ SOCIALE (7%) - 1 variable
                % Population migrants/étrangers
            F. OFFRE (6 variables) ← NOUVEAU
                Population totale
                Nombre médecins généralistes
                Densité médicale (auto-calc)
                Ratio besoin/offre (auto-calc)
                Présence centre santé
                Présence pharmacie


    - Score Attractivité 
        Suivant plusieurs entrées faire un score par ville pour en déduire un score sur 100, les entrés possible sont les suivante :

            A. VIABILITÉ ÉCONOMIQUE (20%) - 4 variables
                Budget municipal
                Revenu moyen ménage
                Taux chômage
                Prix logement (EUR/m²)
            C. QUALITÉ DE VIE - ÉQUIPEMENTS (15%) - 6 variables
                Nombre écoles primaires
                Nombre collèges-lycées
                Score équipements culturels (cinéma, musée, théâtre, galerie)
                Score commerces essentiels (super, boulangerie, boucherie, pharmacie)
                Nombre restaurants
                Score santé locale (pharmacies, médecins proches)
            D. ENVIRONNEMENT & LOISIRS (15%) - 5 variables
                Distance MER 
                Distance montagne/forêt
                Score loisirs/sports (piscine, foot, tennis, gym, rando, kayak, etc.)
                Fréquence événements (marchés, fêtes, concerts)
                Score environnement (pollution air, eau, nature)
            E. ACCESSIBILITÉ & MOBILITÉ (12%) - 4 variables
                Distance ville importante (réseau professionnel)
                Score transport (gare, bus, aéroport)
                Population rayon 15km (bassin de patients)
                Distance hôpital urgent
            F. LOGEMENT & IMMOBILIER (10%) - 2 variables
                Disponibilité logements (% en vente/location)

- Visualisation
    - Cartes des 3 régions avec pour chaque ville le score médical
    - Cartes des 3 régions avec pour chaque ville le score d'attractivité

#### Actions à réaliser

| Action | Responsable | Échéance | Statut |
|---|---|---|---|
| Choisir les 3 départements de Nouvelle-Aquitaine | Équipe | 13/10/2026 | ✅ Fait (17, 23, 24) |
| Lister une source de données par variable dans `Liens_BDD.md` | Équipe | 13/10/2026 | ✅ Fait |

### Réunion 2 — 13/10/2026 {#reunion-2}

#### Points discutés

- Choix des départements et recherche des bases de données manquantes dans `Liens_BDD.md`.
- Critère principal pour choisir les bases : l'**échelle communale**. Une donnée fournie par département n'a que 3 valeurs et ne différencie pas les communes sur la carte.
- Sources trouvées pour les variables sans base toute faite :
    - Fréquence événements : DATAtourisme (source principale), liste des festivals (Ministère de la Culture), marchés via OpenStreetMap.
    - Score environnement : indices ATMO (air), Hub'Eau (eau potable), Observatoire des territoires / Corine Land Cover et INPN (nature).
    - Distance mer : trait de côte Histolitt + contours des communes, calcul en Lambert-93.
    - Distance montagne/forêt : BD Forêt V2 (IGN), périmètres de massifs et communes loi Montagne.
- Ajout de la **BPE (INSEE)** : une seule base par commune qui couvre commerces, santé (pharmacies D307, urgences D106, maisons de santé D113, médecins D265), écoles, sports, culture et transports. Préférée à la BNCO (OpenStreetMap, incomplète en zone rurale).
- Point d'attention : la mortalité et la morbidité pèsent 60 % du score médical, mais les sources trouvées sont au mieux départementales.

#### Décisions prises

- Départements étudiés : la Creuse, la Dordogne et la Charente-Maritime.

Pour commencer, nous sélectionnerons trois ou quatre bases de données afin de produire un premier rendu.

Carte du score médical

    - APL médecin généraliste (DREES) : Ratio besoin/offre
    - Population par âge (INSEE) Vérifier quelles donne bien le code commune pour relier chaque personne à la ville. : % Population selon l'age
    - Établissements de santé (FINESS / fichier établissements) : Présence centre de santé / pharmacie
    - Taux de mortalité générale

Carte du score d’attractivité

    - Revenus des ménages (INSEE Filosofi) : Revenu moyen ménage
    - Prix immobilier DVF par commune : Prix logement (EUR/m²)
    - Équipements : Score commerces essentiels (super, boulangerie, boucherie, pharmacie, restaurant)

#### Actions à réaliser

| Action | Responsable | Échéance | Statut |
|---|---|---|---|
| Compléter les liens manquants dans `Liens_BDD.md` | Équipe | 21/10/2026 | ✅ Fait |
| Ajouter la BPE dans `Liens_BDD.md` | Arthur | 21/10/2026 | ✅ Fait |
| Confirmer que la base population par âge est à l'échelle communale | Sarah | 21/10/2026 | ✅ Fait (P22_POP par tranche d'âge dans les données médicales) |
| Trouver des données de mortalité / morbidité plus fines que le département | Ghada | — | ❌ Abandonné le 15/12 (hors périmètre) |

### Réunion 3 — 21/10/2026 {#reunion-3}

#### Points discutés

- Filtrage de toutes les bases sur les départements 17, 23 et 24 (scripts Python, `.venv` avec pandas + openpyxl).
- Niveau de vie : FILOSOFI 2023 (1 220 communes). Les petites communes ont des valeurs masquées (secret statistique).
- Prix immobilier : le fichier Terralyse ne couvre que les communes de plus de 2 000 habitants (117 communes). Remplacé par les **Statistiques DVF d'Etalab** (5 ans cumulés), qui couvrent 1 218 communes sur 1 220. Les anciens codes de communes fusionnées sont vides et ignorés à la jointure.
- Score commerces essentiels calculé depuis la BPE (boucherie, boulangerie, épicerie, pharmacie, restaurant, supérette, supermarché), score sur 5. 390 communes n'ont aucun commerce.
- Première fusion `communes_fusion.csv` (revenu + commerces + prix) en gardant les 1 220 communes ; valeurs manquantes laissées à `NULL` plutôt qu'à 0.
- Recherche bibliographique sur le placement des maisons médicales : modèles de localisation p-médian, couverture maximale (MCLP) et p-centre ; étude IRDES (+4 généralistes de moins de 45 ans pour 100 000 hab. après ouverture d'une MSP) ; indicateur APL utilisé par les ARS. Avec 2 sites par département, on peut tester toutes les paires de communes.

#### Décisions prises

- Prétraitement sur le mini-projet effectué par Sarah et Arthur.
- Roua commence le modèle pour obtenir un score médical et d'attractivité.
- Jointures toujours faites sur le code INSEE, en partant de la liste des 1 220 communes (`how="left"`).

#### Actions à réaliser

| Action | Responsable | Échéance | Statut |
|---|---|---|---|
| Fusionner revenu, commerces et prix immobilier | Arthur | 21/10/2026 | ✅ Fait |
| Préparer les données du score médical (APL, population, FINESS) | Sarah | 13/11/2026 | ✅ Fait |
| Premier modèle de score | Roua | 13/11/2026 | ✅ Fait (régression attractivité) |

### Réunion 4 — 13/11/2026 {#reunion-4}

#### Points discutés

- **Score équipements culturels** (BPE, domaine F3) : 7 types gardés (cinéma, musée/exposition, spectacle, bibliothèque, conservatoire, jardin remarquable, archives), 692 équipements. Score sur 10 = diversité (5 pts) + volume (5 pts), bibliothèques pondérées à 0,5. Les galeries d'art n'existent pas dans la BPE. 502 communes ont un score non nul.
- **Écoles** (annuaire de l'Éducation nationale) : 1 270 établissements ouverts, comptés par commune et par type (maternelle, élémentaire, collège, lycée). Les sections (SEGPA, SEP) ne sont pas comptées pour éviter les doublons.
- **Score sportif** (recensement des équipements sportifs) : 7 935 équipements, score sur 100 = diversité des familles (50 pts) + volume (50 pts). 62 équipements avec un ancien code commune rattachés par GPS. Scores très tassés vers le bas (médiane 4,6/100).
- **Score transport** : arrêts de bus et gares par commune, plus les aéroports à lignes régulières (La Rochelle et Bergerac). Score sur 100.
- **Demandeurs d'emploi** (France Travail) : seulement 31 communes de plus de 5 000 habitants. Remplacé ensuite par le taux de chômage INSEE (recensement) pour couvrir toutes les communes.
- **Budget communal** (OFGL 2025) : budget principal + budgets annexes, 1 218 communes (Le Mung et Saint-Hilaire-le-Château absents).
- **Logements vacants** (LOVAC) : taux calculable pour 466 communes seulement ; 754 communes masquées par le secret statistique (valeur `null`).
- Roua : premier jeu de scores d'attractivité par régression et jeu de diagnostic médical ajoutés dans `Data/`.

#### Décisions prises

- Tous les scores d'équipements suivent la même logique : diversité + volume, ramenés sur 100.
- Les valeurs manquantes restent `null` (pas de 0) tant qu'on ne sait pas les imputer.

#### Actions à réaliser

| Action | Responsable | Échéance | Statut |
|---|---|---|---|
| Calculer les scores culture, sport, transport et le comptage des écoles | Arthur | 13/11/2026 | ✅ Fait |
| Filtrer budget, chômage et logements vacants sur 17/23/24 | Arthur | 13/11/2026 | ✅ Fait |
| Combler les manques du taux de vacance (total logements INSEE) | Sarah | 14/12/2026 | ✅ Fait (imputation par la médiane du département) |
| Tester une échelle logarithmique pour la part volume des scores | Roua / Ghada | — | 🟡 À décider |

### Réunion 5 — 14/12/2026 {#reunion-5}

#### Points discutés

- **Distance à la mer** calculée pour les 34 746 communes de métropole. Le trait de côte a été reconstruit à partir des contours des communes (contour extérieur moins les frontières terrestres), Histolitt n'ayant pas pu être téléchargé. Distance en Lambert-93 du centroïde à la côte Manche/Atlantique, communes littorales à 0 km. Vérifications : Bordeaux 40 km, Nantes 39 km, Paris 149 km. Limite : quelques km d'écart le long des estuaires (Gironde, Loire, Seine). Résultat filtré dans `Data/Score_Attractivite/Détails/distance_mer.csv`.
- **Base attractivité consolidée** : `Data/Score_Attractivite/base_attractivite_communes.csv`, 1 220 communes, toutes les variables par section (A économie, C équipements, D environnement & loisirs, E accessibilité, F logement). Les fichiers sources sont dans `Détails/`.
- Nouvelles variables : distance à une ville de 25 000 habitants et distance aux urgences (avec le nom de la commune la plus proche), score santé locale (médecins et pharmacies pour 10 000 hab.), taux de chômage INSEE.
- **Manques comblés** dans la base attractivité, signalés par les colonnes `*_impute` :
    - Commerces : 390 communes → 0 (aucun commerce)
    - Niveau de vie : 93 communes → médiane du département
    - Taux de vacance : 754 communes → médiane du département
    - Prix des maisons : 2 communes → médiane du département
    - Budget : 2 communes → budget par habitant médian du département × population
- **Score médical** (`Data/Score_medical/`) : APL médecins généralistes, population par âge, maisons de santé, décès 2022, zones sous-denses (APL < 2,5) et chute de l'APL après les départs en retraite. Le fichier `diagnostic_besoin_maison_medicale.csv` classe les communes :
    - 40 communes « Besoin prioritaire »
    - 495 communes « À étudier – tension médicale »
    - 685 communes « Besoin faible ou déjà couvert »
    - En tête : Capdrot (24), Royère-de-Vassivière (23), Port-des-Barques (17), Bonnat (23), Fresselines (23).
- Restructuration du dépôt : `Data/Score_medical/` et `Data/Score_Attractivite/` (+ `Détails/`), ajout du `.gitignore`.

#### Décisions prises

- La distance à la mer retenue est la distance à la côte Manche/Atlantique (`dist_mer_km`).
- Les valeurs imputées restent repérables (colonnes `revenu_impute`, `budget_impute`, `prix_maison_impute`, `vacance_imputee`) pour pouvoir les exclure d'un test ou les signaler dans le rapport.

#### Actions à réaliser

| Action | Responsable | Échéance | Statut |
|---|---|---|---|
| Mettre à jour les statuts de `Liens_BDD.md` (nouveau statut ✅ Traité avec le fichier et la colonne de chaque variable) | Arthur | 14/12/2026 | ✅ Fait |
| Calculer le score d'attractivité sur 100 à partir de la base consolidée (pondérations par section) | Roua / Ghada | | ✅ Fait le 15/12/2026 (voir [mise à jour](#maj-2026-12-15)) |
| Finaliser le score médical et choisir les 2 sites par département (test de toutes les paires) | Roua / Ghada | | ✅ Fait le 15/12 (voir [mise à jour](#maj-2026-12-15-medical)) |
| Produire les cartes du score médical et du score d'attractivité | Russel | | À faire |
| Confirmer l'abandon des variables retirées de `Liens_BDD.md` : distance montagne/forêt, fréquence des événements, score environnement, population dans un rayon de 15 km | Équipe | | À décider |
| Trouver le % de population 85+ et préciser 65+ / 50+ (tranches INSEE actuelles : 60-74 et 75+) | Sarah | | ❌ Abandonné le 15/12 (non utilisé par les scores) |

### Mise à jour — 15/12/2026 {#maj-2026-12-15}

Travail réalisé hors réunion.

#### Changements

- **Score d'attractivité calculé et validé** avec un script unique, `scripts/score_attractivite/score_attractivite_complet.py`. Il remplace les deux anciens scripts, rangés dans `scripts/score_attractivite/old/`.
- **Méthode** (détails dans le `README.md`) :
    - 4 piliers à 25 % chacun : économie, accessibilité, environnement, équipements ;
    - chaque indicateur est converti en percentile de 0 à 100 ;
    - le chômage est lissé vers la moyenne du département ;
    - les équipements sont comptés en nombre de types présents, pas en nombre d'établissements.
- **Variables exclues du score** : budget par habitant (trop instable dans les petites communes), taux de vacance (imputé pour 62 % des communes). Le prix au m² ne sert pas au calcul, il sert à valider le score.
- **Validation ajoutée** : contrôle des données d'entrée, robustesse aux poids et aux indicateurs, biais de taille, comparaison avec le prix au m². Les résultats sont écrits dans `rapport_validation.txt`.
- **Modèle de prédiction du score abandonné** (`old/modele_score.py`) : il ne faisait que réapprendre la formule à partir des mêmes données.
- **Fichier de sortie simplifié** : `base_score_attractivite.csv` ne contient plus que `Code commune (INSEE) ; Commune ; Score`.

#### Résultats

- Classement robuste : corrélation médiane de 0,98 avec 500 jeux de poids tirés au hasard. Le top 20 dépend en revanche fortement du pilier environnement (proximité de la mer).
- Corrélation entre le score et le prix au m² : 0,61 au total. Par département, elle vaut 0,81 en Charente-Maritime, 0,11 dans la Creuse et 0,20 en Dordogne.
- Top 5 : Nieul-sur-Mer, Marsilly, Aytré, Saint-Laurent-de-la-Prée, Châtelaillon-Plage (toutes en Charente-Maritime).
- Le score reste lié à la taille de la commune (corrélation de 0,79 avec la population).

#### Actions à réaliser

| Action | Responsable | Échéance | Statut |
|---|---|---|---|
| Produire la carte du score d'attractivité à partir de `base_score_attractivite.csv` (jointure sur le code INSEE) | Russel | | À faire |
| Décider si l'on garde les poids égaux ou si l'on corrige le biais de taille dans le score final | Équipe | | 🟡 À décider |

### Mise à jour — 15/12/2026 : score médical {#maj-2026-12-15-medical}

Travail réalisé hors réunion.

#### Changements

- **Score médical calculé par la formule officielle de l'APL** (méthode E2SFCA de la DREES), sans modèle à entraîner. Détails dans le `README.md`, section « Score médical ».
- **Nouvelles données** :
    - médecins généralistes par commune, tirés de l'Annuaire santé (RPPS) : 1 080 médecins de ville dans 270 communes, centres de santé exclus ;
    - APL officielles 2022, 2023 et 2024 de la DREES (la base de Sarah contenait déjà l'APL 2024).
- **Base unique** : `Data/Score_Medical/base_score_medical.csv` (1 220 communes, 41 colonnes).
- **Méthode** : APL future = APL officielle 2024 + hausse calculée par la formule quand on ajoute une maison de 3 médecins. Une commune est sous-dense quand son APL est inférieure à 2,5.
- **Score** : nombre d'habitants qui sortent de la sous-densité si la maison est ouverte dans la commune, ramené sur 100 (100 = Montagrier). Un rang unique par département permet d'afficher N communes par département.
- **Fichier pour la visualisation** : `output_score/score_apl.csv` (`Code commune (INSEE) ; Commune ; Département ; Score ; Rang dans le département`).
- **Machine learning gardé comme vérification** (`prediction_apl.py`) : R² de 0,43 en validation spatiale, avec 28 variables. Les modèles plus complexes et le réseau de neurones ne font pas mieux.
- **Nettoyage** : suppression de l'ancien script `modeles_apl (2).py`, du notebook, des anciens graphiques et des fichiers RPPS/Ameli inutiles. L'extraction brute du RPPS (836 Mo) est ajoutée au `.gitignore`.

#### Résultats

- 181 402 habitants vivent en zone sous-dense (426 communes).
- 2 maisons de 3 médecins par département :
    - Charente-Maritime : Barzan + Nachamps, 12 188 habitants sortis de la sous-densité ;
    - Creuse : Bonnat + Augères, 12 947 habitants ;
    - Dordogne : Montagrier + Singleyrac, 20 887 habitants.
- Au total, la population en zone sous-dense passe de 181 402 à 135 379 habitants.
- En imposant des communes d'au moins 1 000 habitants (`--pop-min 1000`) : Andilly + Cozes, Bonnat + Gouzon, Tocane-Saint-Apre + Sigoulès-et-Flaugeac, soit 34 699 habitants.

#### Actions à réaliser

| Action | Responsable | Échéance | Statut |
|---|---|---|---|
| Produire la carte du score médical à partir de `output_score/score_apl.csv` (jointure sur le code INSEE, filtre sur le rang) | Russel | | À faire |
| Décider si les maisons peuvent aller dans de petits villages ou s'il faut une taille minimale (`--pop-min`) | Équipe | | 🟡 À décider |
| Décider comment combiner le score médical et le score d'attractivité pour le choix final | Équipe | | ✅ Décidé le 15/12 : pas de combinaison, deux cartes séparées |

---

### Mise à jour — 15/12/2026 : recadrage de la problématique {#maj-2026-12-15-recadrage}

Décision d'Arthur, hors réunion.

- **Problématique reformulée** : « Où un conseiller régional doit-il placer 2 maisons médicales dans son département pour avoir le plus grand impact sur l'accès aux soins ? ». « Impact sanitaire » devient « accès aux soins », car le score médical mesure l'APL et non l'état de santé.
- **Livrable** : deux cartes séparées, une pour le score médical (`output_score/score_apl.csv`), une pour le score d'attractivité (`output_score/base_score_attractivite.csv`). Les deux scores ne sont pas combinés.
- **Hors périmètre** : l'évolution future (population, mortalité, natalité, départs en retraite des médecins), la mortalité et la morbidité par commune.
- Documents alignés : `IES problématique.md`, `README.md`, `Liens_BDD.md` et ce suivi.

---

## Avancement individuel

| Membre | Rôle | Réalisé | En cours / à faire |
|---|---|---|---|
| Arthur | Gestion de projet | Suivi de projet, `Liens_BDD.md` et README à jour, filtrage 17/23/24, scores culture, sport, transport, écoles, budget, vacance, distance à la mer, base attractivité consolidée, score d'attractivité calculé et validé (15/12), score médical par la formule de l'APL, base médicale unique et médecins RPPS (15/12) | Coordination des scores finaux et du rendu |
| Sarah | Pré-traitement | Fusion des données communales, APL et distance aux généralistes (`APL_medecin_distance_BPE25_recalcule.csv`) | — |
| Russel | Visualisation | Source « disponibilité des logements » | Cartes des deux scores (`score_apl.csv`, `base_score_attractivite.csv`) |
| Roua | Modèle | Régression du score d'attractivité, jeu de diagnostic médical | Score médical final, choix des 2 sites |
| Ghada | Modèle | Sources mortalité / morbidité dans `Liens_BDD.md`, notebook attractivité | Scores finaux |

## Points ouverts

- ~~Mortalité et morbidité (60 % du score médical) : les sources restent départementales. Il faut soit trouver des données plus fines (CépiDc, Géodes), soit revoir les pondérations.~~ Réglé le 15/12 : le score médical repose désormais sur l'APL et la formule de la DREES, sans mortalité ni morbidité.
- ~~Le taux de vacance est imputé pour 754 communes sur 1 220 : son poids dans le score est à discuter.~~ Réglé le 15/12 : il est exclu du score d'attractivité.
- ~~Les scores d'équipements sont tassés vers le bas à cause de La Rochelle : envisager une échelle logarithmique ou un rapport à la population.~~ Réglé le 15/12 : le score compte les types d'équipements et utilise des percentiles.
- Le score d'attractivité reste lié à la taille des communes (corrélation de 0,79), et sa validation par le prix est faible dans la Creuse et en Dordogne.
- Score médical : il favorise souvent de petits villages au centre d'un secteur sous-doté. Décider si l'on impose une taille minimale (`--pop-min`).
- Score médical : le RPPS date de 2026 et l'APL de 2024. Les médecins des départements voisins ne sont pas comptés dans la hausse.
