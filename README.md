# IES-Dataviz

Projet IES (ESEO, S9) : **où un conseiller régional doit-il placer 2 maisons médicales dans son département pour avoir le plus grand impact sanitaire ?**

Périmètre : les 1 220 communes de Charente-Maritime (17), de la Creuse (23) et de la Dordogne (24). Toutes les tables sont jointes sur le **code INSEE** de la commune (`CODE_COMMUNE`, `COM`, `DEPCOM` ou `CODGEO_26` selon le fichier).

Équipe : Arthur (gestion de projet), Sarah (pré-traitement), Russel (visualisation), Roua et Ghada (modèle).

## Documents

| Fichier | Contenu |
|---|---|
| `Suivi-projet.md` | Comptes-rendus de réunion, actions, avancement de chacun |
| `Liens_BDD.md` | Source et statut de chaque variable des deux scores |
| `IES problématique.md` | Notes de départ sur la problématique |

## Données

```
Data/
├── Score_medical/
│   ├── APL_medecin_distance.csv               APL médecins généralistes + population par âge
│   └── diagnostic_besoin_maison_medicale.csv  Score de besoin et décision par commune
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
    └── modeles_apl (2).py
```

## Score médical

`diagnostic_besoin_maison_medicale.csv` contient l'APL, la population par tranche d'âge, les maisons de santé existantes, les décès 2022, la zone sous-dense (APL < 2,5) et la chute de l'APL après les départs en retraite. Résultat au 14/12/2026 : 40 communes en besoin prioritaire, 495 à étudier, 685 en besoin faible ou déjà couvert.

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
