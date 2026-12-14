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