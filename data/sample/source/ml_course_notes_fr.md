# Cours ENG-342 — Apprentissage automatique
## Notes de cours (document fictif créé pour l'évaluation de DocuMind AI)

Établissement : École d'ingénieurs Horizon (établissement fictif). Année universitaire 2026-2027.
Enseignante responsable : Pr. Salma Benali.

## 1. Organisation du cours

Le cours ENG-342 comprend 12 séances de trois heures, réparties sur un semestre. Il présente les méthodes d'apprentissage supervisé et leur évaluation rigoureuse.

## Modalités d'évaluation

- Examen final écrit : 50 % de la note finale.
- Projet en groupe : 30 % de la note finale.
- Travaux pratiques (TP) notés : 20 % de la note finale.

Les supports de cours sont publiés chaque semaine sur la plateforme pédagogique de l'école. La présence aux TP est obligatoire.

<!-- pagebreak -->

## 2. La régression logistique

La régression logistique est un modèle linéaire de classification. Elle calcule une combinaison linéaire des variables d'entrée, puis applique la fonction sigmoïde, sigma(z) = 1 / (1 + exp(-z)), qui transforme le score en une probabilité comprise entre 0 et 1.

Les paramètres sont appris en minimisant la perte d'entropie croisée (log loss) par descente de gradient.

Pour limiter le surapprentissage, on ajoute une régularisation L2. Dans scikit-learn, l'intensité de la régularisation est contrôlée par le paramètre C : une petite valeur de C correspond à une régularisation forte. Dans les exemples du cours, on utilise la valeur par défaut C = 1,0.

Pour un problème à plus de deux classes, on utilise la stratégie multinomiale (softmax).

<!-- pagebreak -->

## 3. Évaluation des modèles

L'exactitude (accuracy) est trompeuse lorsque les classes sont déséquilibrées. On utilise donc les indicateurs suivants :

- Précision = VP / (VP + FP), où VP désigne les vrais positifs et FP les faux positifs.
- Rappel = VP / (VP + FN), où FN désigne les faux négatifs.
- Score F1 = 2 × Précision × Rappel / (Précision + Rappel).

La matrice de confusion permet d'analyser les erreurs classe par classe.

Pour estimer la performance de généralisation, le cours recommande la validation croisée stratifiée avec k = 5 plis. Le jeu de test final ne doit jamais être utilisé pendant le choix des hyperparamètres, sinon on introduit une fuite de données.

<!-- pagebreak -->

## 4. Projet final

Le projet final se réalise en groupes de 2 à 3 étudiants. Chaque groupe choisit un jeu de données public, entraîne au moins deux modèles et compare leurs performances.

Le rapport ne doit pas dépasser 10 pages. Il est à rendre au plus tard le 15 janvier 2027 sur la plateforme pédagogique. Une soutenance orale est organisée la semaine suivante.
