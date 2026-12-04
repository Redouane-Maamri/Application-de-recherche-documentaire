# Fiche de suivi, semaine 3 : version déployée, évaluée, soutenue

**Semaine du 30 novembre au 6 décembre 2026 · Groupe DocuMind AI**

## 1. Identification du groupe

| Élément | Réponse |
| --- | --- |
| Nom du groupe | DocuMind AI |
| Projet | DocuMind AI — assistant documentaire local (classification et RAG), projet n° 1 du catalogue |
| Dépôt GitHub | https://github.com/Redouane-Maamri/Application-de-recherche-documentaire |
| Version | documind-ai 0.3.0 |

## 2. Livrable de la semaine (L3)

| Attendu | État | Preuve dans le dépôt |
| --- | --- | --- |
| Lancement par double-clic (Windows, macOS, Linux) | Lanceur testé sur une copie neuve sous macOS ; fichier Windows à valider | `DocuMind.bat`, `DocuMind.command`, `documind.sh`, `launcher.py` |
| Lancement en une commande sur une machine vierge | Image construite et testée : conteneur sain, import d'un PDF et réponse correcte | `Dockerfile`, `compose.yaml` ; `docker compose up --build` |
| Intégration continue | Configurée : lint, typage, tests, construction de l'image, test de santé ; s'exécute à l'ouverture des pull requests | `.github/workflows/ci.yml` |
| Tests et qualité | 94 tests réussis, couverture 66 %, mypy et ruff sans erreur | `tests/`, `pyproject.toml` |
| Évaluation chiffrée | Banc sur 30 questions, 5 ablations, test d'injection de prompt | `evaluation/`, `results/eval/` |
| Compte rendu | Rédigé (19 pages) | `docs/rapport/DocuMind_AI_Rapport.pdf` |
| Préparation de la soutenance | Plan, script de démonstration, questions probables ; 13 diapositives | `docs/soutenance.md`, `docs/soutenance/DocuMind_AI_Soutenance.pptx` |

## 3. Progression mesurée entre L2 et L3

| Indicateur | L2 | L3 (trois exécutions) |
| --- | --- | --- |
| Exactitude globale | 90 % | 93–97 % |
| Exactitude des citations | 16 % | 64–76 % |
| Refus à tort | 12 % | 0 % |
| Abstentions correctes | 100 % | 100 % |
| Questions croisant deux documents | 33 % | 67–100 % |
| Latence médiane | 4,5 s | 5,3–6,0 s |
| Classifieur (macro-F1, sans fuite) | 0,72 | 0,75 sur 5 types et 38 documents (6 modèles comparés, dont un réseau de neurones entraîné de zéro) ; jeu de test séparé 8/8 |
| Test d'injection de prompt | — | 2/4 avec le prompt seul, 4/4 avec le filtre |

Principales modifications : 5 passages au lieu de 3 (au plus 3 par document), citations numérotées converties en fichier et page, seuil de pertinence, filtre anti-injection, validation des fichiers, journal d'audit, classifieur évalué par document avec un seuil « non classé », interface réduite à deux pages.

## 4. Écarts et blocages

| Écart ou blocage | Cause | Action |
| --- | --- | --- |
| API FastAPI non réalisée | Priorité donnée à l'évaluation, Docker et CI | Écart justifié dans le compte rendu |
| Classifieur entraîné sur 7 documents, imports presque tous « non classés » | 3 types seulement ; probabilités presque uniformes (régularisation trop forte) | 31 documents publics ajoutés (5 types, source et licence notées), C = 100 ; le type et la confiance s'affichent à l'import |
| Résultats variables d'une exécution à l'autre | Modèle de 3 milliards de paramètres | Résultats présentés en fourchettes sur trois exécutions |
| Travail livré sur des branches, non encore fusionné | Pull requests à ouvrir et relire | Ouverture des pull requests et relecture croisée avant fusion dans `main` |

## 5. Contribution par membre

| Membre | Contribution de la semaine | Preuve |
| --- | --- | --- |
| Redouane Maamri | Nettoyage du dépôt, banc d'évaluation, garde-fous, Docker et CI, classifieur v2, interface, compte rendu | Commits du 3 décembre, branches `feat/*` et `docs/report` |
| Mouad Sekkoumi | Tâches attribuées : relecture des pull requests, test d'installation sur machine vierge, extension du jeu de données et de l'évaluation | `CONTRIBUTING.md` |

## 6. Avant la soutenance

1. Ouvrir les pull requests, les faire relire et les fusionner dans `main` au plus tard 48 heures avant.
2. Vérifier la première exécution de l'intégration continue.
3. Répéter la démonstration sur l'application conteneurisée ; chacun répond seul à une question.
