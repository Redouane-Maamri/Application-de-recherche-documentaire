# Fiche de suivi, semaine 2 : MVP mesuré

**Semaine du 23 au 29 novembre 2026 · Groupe DocuMind AI**

> Fiche complétée le 3 décembre 2026 à partir de l'historique Git et des mesures enregistrées dans `results/eval/`. Les écarts avec le planning sont indiqués tels qu'ils se sont produits.

## 1. Identification du groupe

| Élément | Réponse |
| --- | --- |
| Nom du groupe | DocuMind AI |
| Projet | DocuMind AI — assistant documentaire local (classification et RAG), projet n° 1 du catalogue |
| Dépôt GitHub | https://github.com/Redouane-Maamri/Application-de-recherche-documentaire |
| Membres | Redouane Maamri (IA et backend), Mouad Sekkoumi (évaluation et application) |

## 2. Livrable de la semaine (L2 : MVP mesuré)

| Attendu | État | Preuve dans le dépôt |
| --- | --- | --- |
| Parcours complet : import d'un PDF → réponse avec fichier et page | Fonctionnel depuis la semaine 1 (application Streamlit, ChromaDB, Ollama) | `app.py`, `src/pipeline.py`, `src/rag.py` (commits du 16 novembre) |
| Jeu de test et mesure du MVP | **Non réalisé pendant la semaine** ; jeu de 30 questions et mesure de référence produits le 3 décembre | `data/eval/questions.jsonl`, `results/eval/baseline.md` |
| Démonstration de 3 cas tirés au hasard | Disponible depuis le 3 décembre : `python -m evaluation.run_rag --sample 3` | `evaluation/run_rag.py` |

## 3. Résultats mesurés du MVP (référence L2)

Mesure effectuée sur le MVP tel qu'il existait à la fin de la semaine 2 (commit `ec335a0a`), sur 30 questions et 633 passages :

| Indicateur | Résultat L2 |
| --- | --- |
| Exactitude globale | 90 % |
| Exactitude (questions avec réponse) | 88 % |
| Exactitude des citations (fichier et page) | 16 % |
| Refus à tort | 12 % |
| Abstentions correctes (questions sans réponse) | 100 % |
| Recall@5 / MRR | 100 % / 0,81 |
| Latence médiane | 4,5 s |

Erreurs typiques identifiées : citations mal formatées (le modèle recopie mal les noms de fichiers), questions croisant deux documents incomplètes (3 passages seulement), une question anglaise sur un document français mal retrouvée. Classifieur : le score annoncé de F1 = 1,0 venait d'une validation à 2 plis sur 7 documents et n'était pas significatif.

## 4. Écarts et blocages

| Écart ou blocage | Cause | Action |
| --- | --- | --- |
| Aucun commit du 17 novembre au 2 décembre | Avancement non versionné ; dépôt difficile à synchroniser | Travail repris et versionné le 3 décembre |
| Dépôt bloqué : historique divergé entre les deux membres, fusion inachevée | Environnement virtuel (23 000 fichiers) et base vectorielle versionnés | Fusion terminée, fichiers générés retirés du suivi, `.gitignore` corrigé |
| Documents personnels (CV, contrat) présents dans le dépôt public | Dossier d'import versionné par erreur | Retirés du suivi ; corpus de démonstration fictif créé |
| Mesure du MVP non faite à temps | Jeu de test non constitué en semaine 2 | Jeu de 30 questions et banc d'évaluation livrés le 3 décembre |

## 5. Contribution par membre

| Membre | Contribution de la semaine | Preuve |
| --- | --- | --- |
| Redouane Maamri | Aucune contribution versionnée pendant la semaine | Historique Git |
| Mouad Sekkoumi | Aucune contribution versionnée pendant la semaine | Historique Git |

## 6. Objectifs de la semaine 3

1. Débloquer le dépôt et adopter un flux par branches et pull requests relues.
2. Livrer le banc d'évaluation, mesurer le MVP, corriger les erreurs typiques.
3. Ajouter Docker, l'intégration continue et les garde-fous ; refondre l'évaluation du classifieur.
