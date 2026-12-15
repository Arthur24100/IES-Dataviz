# IES-Dataviz

Projet IES (ESEO, S9) : **où un conseiller régional doit-il placer 2 maisons médicales dans son département pour avoir le plus grand impact sur l'accès aux soins ?**

Livrable : **deux cartes séparées** des 3 départements, l'une du score médical, l'autre du score d'attractivité (scores de 0 à 100 par commune). Le lecteur croise les deux cartes pour choisir ; les deux scores ne sont pas combinés en un score unique. L'étude porte sur la situation actuelle (APL 2024, médecins RPPS 2026) : l'évolution future (population, mortalité, départs en retraite des médecins) est hors périmètre. Détails dans `IES problématique.md`.

Périmètre : les 1 220 communes de Charente-Maritime (17), de la Creuse (23) et de la Dordogne (24). Toutes les tables sont jointes sur le **code INSEE** de la commune (`CODE_COMMUNE`, `COM`, `DEPCOM` ou `CODGEO_26` selon le fichier).

Équipe : Arthur (gestion de projet), Sarah (pré-traitement), Russel (visualisation), Roua et Ghada (modèle).

## Documents

| Fichier | Contenu |
|---|---|
| `Suivi-projet.md` | Comptes-rendus de réunion, actions, avancement de chacun |
| `Liens_BDD.md` | Source et statut de chaque variable des deux scores |
| `IES problématique.md` | Problématique, livrables (deux cartes) et périmètre |

## Données

```
Data/
├── Score_Medical/
│   ├── base_score_medical.csv                         Base unique du score médical, produite par construire_base_medicale.py
│   └── Détails/                                       Fichiers sources
│       ├── APL_medecin_distance_BPE25_recalcule.csv      Base de Sarah : APL, population, coordonnées, équipements (1 220 communes)
│       ├── Indicateur d'APL aux médecins généralistes.xlsx  APL officielles 2022, 2023 et 2024 (DREES)
│       ├── medecins_generalistes_rpps_commune.csv         Médecins généralistes par commune (RPPS), produit par extraire_medecins_rpps.py
│       └── ps-libreacces-*/                               Extraction brute du RPPS (836 Mo, non versionnée, voir plus bas)
└── Score_Attractivite/
    ├── base_attractivite_communes.csv         Base consolidée (1 220 communes, toutes les variables)
    └── Détails/                               Un fichier par variable ou par score
```

Format des CSV : séparateur `;`, encodage UTF-8, une ligne par commune.

## Scripts

```
scripts/
├── score_attractivite/
│   ├── score_attractivite_complet.py   Calcul du score d'attractivité + validation
│   └── old/                            Anciennes versions (score_attractivite.py, modele_score.py)
└── score_medical/
    ├── extraire_medecins_rpps.py       1. Compte les médecins généralistes par commune (RPPS)
    ├── construire_base_medicale.py     2. Base unique : base de Sarah + APL 2022-2024 + médecins RPPS
    ├── simulation_apl_formule.py       3. Calcule l'APL après ajout de médecins et produit le score (formule DREES)
    └── prediction_apl.py               Vérification par machine learning (facultatif, demande scikit-learn)
```

Chaque script se lance depuis n'importe quel dossier (bouton ▶ de VS Code ou `python scripts/score_medical/<script>.py`) : les chemins par défaut partent de la racine du projet.

Sorties :

```
output_score/
├── base_score_attractivite.csv     Score d'attractivité (code, commune, score)
├── score_apl.csv                   Score médical pour l'équipe visualisation (code, commune, département, score, rang)
├── score_apl_detail.csv            Même chose avec toutes les colonnes de calcul
├── simulation_formule/             Rapport, contrôle de la formule, carte, classement des emplacements
└── prediction_apl/                 Rapport et graphiques du modèle de machine learning
```

## Score médical

### En bref

Le score médical répond à la question : **si l'on ouvre dans cette commune une maison de santé de 3 médecins généralistes, combien d'habitants sortent de la zone sous-dense ?** Le résultat est ramené sur 100 : 100 correspond à la meilleure commune des 3 départements (Montagrier, en Dordogne, avec 10 457 habitants sortis de la sous-densité). Une commune à 50 a deux fois moins d'impact. Une commune à 0 n'en a aucun, en général parce que son secteur est déjà bien couvert.

Il n'y a pas de modèle à entraîner : on applique la formule officielle de l'APL de la DREES.

### Chaîne de calcul

```
python scripts/score_medical/extraire_medecins_rpps.py      -> Data/Score_Medical/Détails/medecins_generalistes_rpps_commune.csv
python scripts/score_medical/construire_base_medicale.py    -> Data/Score_Medical/base_score_medical.csv
python scripts/score_medical/simulation_apl_formule.py --meilleurs
                                                            -> output_score/score_apl.csv (+ simulation_formule/)
```

Options utiles de `simulation_apl_formule.py` :

| Option | Effet |
|---|---|
| `--meilleurs` | Cherche les 2 meilleurs emplacements dans chaque département |
| `--simuler 23025:3` | Teste un scénario précis : 3 médecins à Bonnat (code INSEE 23025). Option répétable : `--simuler 23025:3 --simuler 24259:3` |
| `--nb-maisons 2`, `--nb-medecins 3` | Nombre de maisons par département et de médecins par maison |
| `--pop-min 1000` | N'accepte comme emplacement que les communes d'au moins 1 000 habitants |
| `--departement 24` | Limite le calcul à un département (17, 23, 24 ou tous) |

### Les données

- **APL officielle 2024** (DREES, fichier xlsx) : l'Accessibilité Potentielle Localisée, en consultations par an et par habitant standardisé. Une commune est **sous-dense** quand son APL est inférieure à 2,5. La base de Sarah contenait déjà exactement l'APL 2024 (vérifié par le script). Les APL 2022 et 2023 sont ajoutées pour voir l'évolution.
- **Médecins généralistes par commune** : Annuaire santé (RPPS), extraction en libre accès. On garde les médecins de médecine générale (savoir-faire SM53, SM26, SM54) qui exercent en cabinet (secteurs SA07, SA08, SA09). Les centres de santé (SA05) sont exclus, car tous leurs médecins sont déclarés au siège (57 à Ajain, 72 à Bellegarde). Un médecin qui exerce sur plusieurs sites compte pour une fraction sur chacun (colonne `etp_cabinet`).
- **Population et coordonnées** des communes : base de Sarah.

Le fichier RPPS brut (836 Mo) est trop gros pour GitHub et n'est pas versionné. Pour le retrouver : data.gouv.fr, jeu « Annuaire santé : extractions des données en libre accès des professionnels de santé (RPPS) », fichier `PS_LibreAcces`. Le décompresser dans `Data/Score_Medical/Détails/` (dossier `ps-libreacces-AAAAMMJJhhmm/`). Le script prend automatiquement le plus récent.

### La formule de l'APL (méthode E2SFCA de la DREES)

1. **Temps de trajet** entre deux communes : distance à vol d'oiseau × 1,78 min/km.
2. **Poids selon le temps** : 1 à moins de 10 min, 2/3 entre 10 et 15 min, 1/3 entre 15 et 20 min, 0 au-delà.
3. **Offre d'un médecin** : son activité (4 679 consultations par an, moyenne calée une fois pour que la formule soit au niveau de l'APL officielle) est partagée entre tous les habitants qu'il peut atteindre, pondérés par le temps.
4. **APL d'une commune** : somme, sur tous les médecins accessibles, de ce qu'ils offrent par habitant, pondérée par le temps.

La formule recalculée ne retrouve pas exactement l'APL officielle (corrélation de 0,58) : la DREES utilise les temps de trajet par la route, l'activité réelle de chaque médecin et les médecins des départements voisins. C'est pourquoi on garde l'APL officielle et on ne prend à la formule que la **hausse** due aux nouveaux médecins :

```
APL après ouverture = APL officielle 2024 + hausse due aux médecins ajoutés
```

La hausse est exacte : elle ne dépend que des nouveaux médecins, des populations et des distances. Les colonnes `APL_future` et `statut_futur` des fichiers de sortie désignent l'APL **après l'ouverture** des maisons, pas une projection dans le temps.

### Du calcul au score

Pour chaque commune c :

1. on ajoute une maison de 3 médecins à c et on calcule la hausse d'APL dans toutes les communes à moins de 20 min ;
2. on compte les habitants des communes qui passent de sous-dense (APL < 2,5) à non sous-dense ;
3. `Score = 100 × habitants sortis de la sous-densité ÷ maximum des 1 220 communes`, arrondi à 0,1.

Le **rang dans le département** est unique (1, 2, 3…) : en cas d'égalité de score, on départage par la hausse d'APL multipliée par le nombre d'habitants concernés. Pour afficher N communes par département, il suffit de filtrer `Rang dans le département <= N`.

Colonnes de `output_score/score_apl.csv` :

| Colonne | Contenu |
|---|---|
| `Code commune (INSEE)` | Clé de jointure avec les autres fichiers |
| `Commune` | Nom |
| `Département` | Charente-Maritime, Creuse ou Dordogne |
| `Score` | Score d'impact de 0 à 100 |
| `Rang dans le département` | 1 = meilleur emplacement du département |

Le score classe les communes une par une. Pour les **2 maisons** d'un département, `--meilleurs` choisit la 1re, puis la 2e en tenant compte de la 1re (deux maisons voisines couvriraient les mêmes habitants). Le choix final est dans `simulation_formule/rapport_simulation_formule.txt`.

### Résultats (2 maisons de 3 médecins par département)

| Département | Emplacements retenus | Habitants sortis de la sous-densité |
|---|---|---|
| Charente-Maritime | Barzan + Nachamps | 12 188 |
| Creuse | Bonnat + Augères | 12 947 |
| Dordogne | Montagrier + Singleyrac | 20 887 |

Au total, la population en zone sous-dense passe de 181 402 à 135 379 habitants. Avec `--pop-min 1000` (seulement des communes d'au moins 1 000 habitants), on obtient Andilly + Cozes, Bonnat + Gouzon et Tocane-Saint-Apre + Sigoulès-et-Flaugeac, pour 34 699 habitants au total.

### Limites

- Situation actuelle uniquement : pas de projection de la population ni des départs en retraite des médecins (hors périmètre).
- Distances à vol d'oiseau et activité moyenne des médecins, au lieu de la route et de l'activité réelle.
- Les médecins des départements voisins ne sont pas comptés dans la hausse.
- Le RPPS date de 2026 et l'APL de 2024 : des médecins ont pu arriver ou partir entre-temps.
- La formule favorise souvent de petits villages placés au centre d'un secteur sous-doté. Une maison de santé s'installe plutôt dans un bourg : `--pop-min` permet d'imposer une taille minimale.
- Avec une zone d'attraction de 30 min au lieu de 20, les communes choisies changent, mais les secteurs et le nombre d'habitants restent proches (test fait automatiquement par `--meilleurs`).

### Vérification par machine learning (`prediction_apl.py`)

Ce script prédit l'APL 2024 à partir de 28 variables (médecins RPPS, distance au médecin le plus proche, population, équipements, etc.). Il compare 5 modèles (Ridge, forêt aléatoire, gradient boosting, réseau de neurones, Ridge + forêt) avec une validation spatiale : les communes sont regroupées en 10 zones géographiques, et on teste aussi sur un département jamais vu à l'entraînement.

Le meilleur modèle (Ridge + forêt) obtient un R² de 0,43 sur des zones non vues et de 0,41 sur un département non vu. Les modèles plus complexes, dont le réseau de neurones, ne font pas mieux : la limite vient des données disponibles, pas du modèle. Le modèle sert donc de vérification, et le score final repose sur la formule, qui est exacte pour la hausse. Le script demande scikit-learn et utilise `n_jobs=1` (sur Mac, le calcul parallèle provoque l'erreur « No space left on device »).

## Score attractivité

Organisation des colonnes, par section du modèle :

A. Économie : niveau de vie médian, taux de chômage (et les nombres de chômeurs et d'actifs), population, budget principal et budget global. Le budget est aussi donné par habitant, ce qui est plus juste pour comparer une petite commune à une grande.
C. Équipements : écoles par type, médecins, pharmacies et score santé, les 7 types de commerces et le score commerces.
D. Environnement et loisirs : culture et sport (nombre d'équipements, diversité, score), distance à la mer et commune littorale.
E. Accessibilité : arrêts de bus, gares, aéroport, score transport, distance à une ville de 25 000 habitants et aux urgences, avec le nom de la ville ou de la commune concernée.
F. Logement : nombre de ventes de maisons, prix moyen et prix médian au m², taux de vacance des logements.

Manques comblés :

Variable	Communes concernées	Valeur utilisée
Commerces	390	0 (aucun commerce)
Niveau de vie	93	médiane du département
Taux de vacance	754	médiane du département
Prix des maisons	2	médiane du département
Budget	2 (Le Mung, Saint-Hilaire-le-Château)	budget par habitant médian du département, multiplié par leur population (317 et 224 habitants, source : base des communes de data.gouv)

Prix des maisons : les 119 anciens codes de communes fusionnées ont été rattachés à leur commune actuelle. Les ventes y sont additionnées et les prix moyennés en tenant compte du nombre de ventes. Les 50 anciens codes que je n'ai pas pu rattacher ne comptaient aucune vente, donc rien n'est perdu.

Colonnes de repérage : quatre colonnes en fin de tableau (revenu_impute, budget_impute, prix_maison_impute, vacance_imputee) valent 1 quand la valeur a été imputée. On peut ainsi le signaler dans le rapport, ou exclure ces communes d'un test.

### Calcul du score d'attractivité

Script : `scripts/score_attractivite/score_attractivite_complet.py` (Python 3.9+, numpy, pandas, scipy, scikit-learn).

```bash
python scripts/score_attractivite/score_attractivite_complet.py
```

Sans argument, le script lit `Data/Score_Attractivite/base_attractivite_communes.csv` et écrit dans `output_score/`, quel que soit le dossier d'où on le lance (le bouton ▶ de VS Code marche donc directement). On peut toujours passer un autre fichier en argument et un autre dossier avec `--sortie`.

Il lit uniquement `base_attractivite_communes.csv` et produit deux fichiers :

| Fichier | Contenu |
|---|---|
| `base_score_attractivite.csv` | `Code commune (INSEE) ; Commune ; Score`, trié du meilleur score au moins bon |
| `rapport_validation.txt` | Contrôles des données et résultats de validation |

Le calcul se fait en 4 étapes.

**1. Préparation des données**

- Chômage lissé. Dans une petite commune, un seul chômeur fait varier le taux de plusieurs points. On rapproche donc le taux de la moyenne du département, d'autant plus que la commune compte peu d'actifs : `(chômeurs + 50 × taux du département) / (actifs + 50)`.
- Équipements comptés en **types présents**, pas en nombre d'établissements. Compter les établissements avantagerait les grandes villes, et les rapporter à la population avantagerait les très petites communes. On compte donc les écoles (0 à 4 : maternelle, élémentaire, collège, lycée), la santé (0 à 3 : généraliste, spécialiste, pharmacie), les commerces (0 à 6) et les transports (0 à 3 : bus, gare, aéroport).

**2. Mise de chaque indicateur sur 0 à 100 (percentiles)**

Pour chaque indicateur, on classe les 1 220 communes. La meilleure reçoit 100, la moins bonne 0, et les autres se répartissent entre les deux selon leur rang. Quand une valeur plus faible est meilleure (distance, chômage), on inverse le classement. Avec des rangs plutôt que des valeurs brutes, une valeur extrême comme La Rochelle n'écrase pas les autres communes.

**3. Calcul des 4 piliers** (moyenne de leurs indicateurs)

| Pilier | Indicateurs |
|---|---|
| Économie | niveau de vie médian (↑), chômage lissé (↓) |
| Accessibilité | types de transport (↑), distance à une ville de 25 000 hab. (↓), distance aux urgences (↓) |
| Environnement | distance à la mer (↓), commune littorale (↑) |
| Équipements | types de santé, de commerces et d'écoles (↑), diversité culturelle (↑), diversité sportive (↑) |

↑ : plus la valeur est haute, mieux c'est. ↓ : plus elle est basse, mieux c'est.

**4. Score global**

`Score = (Économie + Accessibilité + Environnement + Équipements) / 4`. Chaque pilier compte pour 25 %.

Exemple : une commune à 80 en économie, 60 en accessibilité, 90 en environnement et 50 en équipements obtient (80 + 60 + 90 + 50) / 4 = **70**.

**Variables exclues volontairement.** Le budget par habitant est trop instable dans les petites communes. Le taux de vacance est imputé pour environ 62 % des communes. Le prix au m² ne sert pas à calculer le score : il sert à le valider.

**Comment lire le score.** Le score est **relatif** : un score de 70 veut dire que la commune fait mieux que la plupart des communes des 3 départements, pas qu'elle est attractive dans l'absolu.

### Validation du score

Tous les résultats sont écrits dans `rapport_validation.txt`.

- **Données d'entrée.** Le script vérifie les colonnes, les doublons, les valeurs manquantes ou négatives, les variables 0/1 et la cohérence entre colonnes (pas plus de chômeurs que d'actifs, par exemple). Il s'arrête s'il trouve une erreur.
- **Robustesse.** Avec 500 jeux de poids tirés au hasard (chaque pilier entre environ 11 % et 42 %), la corrélation médiane avec le classement de base est de **0,98**. Elle reste entre 0,96 et 1 quand on retire un indicateur, et vaut 0,97 avec une normalisation min-max. Le haut du classement dépend en revanche beaucoup du pilier environnement : sans lui, seules 35 % des communes du top 20 y restent.
- **Validation externe par le prix au m²** (1 187 communes avec au moins 5 ventes et un prix non imputé). La corrélation entre le score et le prix vaut **0,61** (IC 95 % : 0,56 à 0,65), contre 0,45 pour la population seule. Par département, elle vaut 0,81 en Charente-Maritime, 0,11 dans la Creuse et 0,20 en Dordogne. Une forêt aléatoire qui prédit le prix à partir des indicateurs du score explique 81 % de ses variations, dont 79 % viennent de la proximité de la mer.

**Limites.**

- Le score reste lié à la taille de la commune (corrélation de 0,79 avec la population), surtout à cause des équipements.
- La validation par le prix est tirée par le littoral : elle est faible dans la Creuse et en Dordogne.
- Les poids égaux sont un choix assumé, pas une vérité.

L'ancien modèle de machine learning qui prédisait le score (`old/modele_score.py`) a été abandonné. Il ne faisait que réapprendre la formule à partir des mêmes données.
