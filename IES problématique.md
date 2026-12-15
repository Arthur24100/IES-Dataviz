# Problématique

**Où un conseiller régional doit-il placer 2 maisons médicales dans son département pour avoir le plus grand impact sur l'accès aux soins ?**

Périmètre : les 1 220 communes de Charente-Maritime (17), de la Creuse (23) et de la Dordogne (24). La situation étudiée est la situation actuelle (APL 2024, médecins RPPS 2026). L'évolution future (population, mortalité, départs en retraite des médecins) est hors périmètre.

## Réponse attendue : deux cartes

| Carte | Question à laquelle elle répond | Fichier |
|---|---|---|
| Score médical | Où une maison de 3 médecins généralistes sortirait-elle le plus d'habitants de la sous-densité (APL < 2,5) ? | `output_score/score_apl.csv` |
| Score d'attractivité | Quelles communes sont les plus attractives pour y vivre, donc pour y faire venir des médecins ? | `output_score/base_score_attractivite.csv` |

Les deux scores vont de 0 à 100 et se joignent sur le code INSEE. Ils sont présentés séparément : le lecteur croise les deux cartes pour choisir. Les 2 emplacements par département proposés par le score médical sont dans `output_score/simulation_formule/rapport_simulation_formule.txt`.

## Paramètres retenus

- Score médical : APL officielle 2024 (DREES), médecins généralistes par commune (RPPS), population standardisée (elle tient compte de l'âge des habitants), temps de trajet entre communes.
- Score d'attractivité : économie (niveau de vie, chômage), accessibilité (transports, distance à une ville de 25 000 habitants et aux urgences), environnement (distance à la mer), équipements (santé, commerces, écoles, culture, sport).

## Hors périmètre

- Projections de population, taux de mortalité et de natalité.
- Départs en retraite et âge des médecins.
- Mortalité et morbidité par commune (données seulement départementales).
- Combinaison des deux scores en un score unique.

## Équipe

- Gestion de projet : Arthur
- Pré-traitement : Sarah
- Visualisation : Russel
- Modèle : Roua, Ghada
