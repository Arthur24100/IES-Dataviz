# IES-Dataviz

Score attractivité : 

Organisation des colonnes, par section de ta liste :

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

Colonnes de repérage : quatre colonnes en fin de tableau (revenu_impute, budget_impute, prix_maison_impute, vacance_imputee) valent 1 quand la valeur a été remplie par moi. Tu peux ainsi le signaler dans ton rapport, ou exclure ces communes d'un test.