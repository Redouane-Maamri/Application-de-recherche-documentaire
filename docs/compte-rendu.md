# DocuMind AI — Compte rendu de projet

**Équipe :** Redouane Maamri, Mouad Sekkoumi · **Établissement :** EMSI · **Module :** Développement et déploiement d'applications intelligentes
**Dépôt :** https://github.com/Redouane-Maamri/Application-de-recherche-documentaire

> Brouillon à relire et compléter par l'équipe. Les sections marquées **[À compléter]** doivent être rédigées par les membres eux-mêmes.

---

## 1. Problème, périmètre et architecture

### 1.1 Problème

Retrouver une information précise dans plusieurs PDF (cours, rapports, manuels, documents administratifs) oblige à les parcourir un par un ; la recherche par mots-clés échoue dès que la question est formulée autrement que le texte. DocuMind AI est un assistant **local** qui (1) classe automatiquement chaque PDF par type et (2) répond aux questions en langage naturel **uniquement à partir des documents**, en citant le fichier et la page. Tout s'exécute sur la machine de l'utilisateur (Ollama), sans API payante et sans envoi des documents à un tiers.

### 1.2 Périmètre livré et écarts avec la fiche de cadrage

| Élément du cadrage | Livré | Écart et justification |
|---|---|---|
| F1 Import et ingestion de PDF | Oui | Ajout de garde-fous : type PDF, 25 Mo, 500 pages, PDF chiffrés refusés, doublons détectés par empreinte SHA-256 |
| F2 Recherche sémantique | Oui | Top-5 parmi 15 candidats, 3 passages maximum par document |
| F3 Réponse avec citations | Oui | Citations numérotées converties en `[Source : fichier, page N]` |
| F4 Filtre par document, historique | Oui | Étendu : plusieurs documents, filtre par **type de document** |
| Jeu de test de 20 questions | **30 questions** | Corpus fictif généré (alternative de repli prévue au livrable 2.4) car les licences des documents publics n'étaient pas vérifiables à temps |
| Classification des documents | Ajoutée | Composant supplémentaire : le type prédit est stocké avec chaque passage et sert de filtre de recherche |
| API FastAPI (« prévue / à confirmer ») | **Non** | L'interface Streamlit appelle directement les modules Python ; priorité donnée à l'évaluation, à Docker et à la CI. **[À compléter si la tâche `feat/api` est réalisée]** |
| Docker et GitHub Actions | Oui | `docker compose up --build` ; CI : lint, typage, tests, construction de l'image et test de santé |

### 1.3 Architecture et parcours d'une requête

![Architecture](architecture.png)
*Figure 1 — Architecture de DocuMind AI (diagramme source dans le README).* **[À compléter : exporter le diagramme Mermaid du README en image]**

**Ingestion d'un PDF.** Le fichier est validé (format, taille, pages, doublon), puis le texte est extrait page par page avec `pypdf`. Deux traitements suivent : (a) le **classifieur** découpe le texte en segments, prédit un type ou « non classé » si la confiance est trop faible ; (b) le texte est découpé en passages de 1 000 caractères (chevauchement 150), vectorisés par `nomic-embed-text` et stockés dans ChromaDB (distance cosinus) avec le fichier, la page et le type. Un registre SQLite conserve les métadonnées de chaque document.

**Question.** La question est vectorisée ; ChromaDB renvoie 15 candidats (restreints aux documents ou types choisis) dont on garde les 5 meilleurs, avec au plus 3 par document. Si aucun document n'est sélectionné et que le meilleur passage est trop éloigné (distance > 0,45), DocuMind répond « information introuvable » **sans appeler le LLM**. Sinon, les passages sont numérotés `[1]…[5]` dans un bloc `<documents>` (budget de 9 000 caractères), `qwen2.5:3b` répond en citant ces numéros, et les numéros sont remplacés par le fichier et la page. Les questions de synthèse (« de quoi parle ce document ») sur un document choisi lisent celui-ci dans l'ordre des pages. Chaque question, import, correction et suppression est journalisé (JSONL).

---

## 2. Choix techniques et alternatives écartées

| Choix retenu | Alternative écartée | Justification mesurée ou argumentée |
|---|---|---|
| LLM local `qwen2.5:3b` (Ollama) | API cloud (GPT, Claude) ou modèle 7B | Gratuit, documents non transmis ; 1,9 Go, fonctionne sur portable. Un 7B doublerait la mémoire et la latence pour un gain non nécessaire sur des questions factuelles (96 % d'exactitude) |
| `nomic-embed-text` sans préfixes de tâche | Préfixes `search_query:` / `search_document:` recommandés par le modèle | **Mesuré** : les préfixes font passer le Recall@5 de 100 % à 96 % (q14 perdue) sur notre jeu de test (ablation B) |
| Distance cosinus | Distance L2 (défaut de Chroma) | Classements identiques mesurés (ablations B et C) car les vecteurs sont normalisés ; le cosinus rend le seuil de pertinence interprétable |
| 5 passages, max. 3 par document | 3 passages (version initiale) | Les questions croisant deux documents passent de 33 % à 67 % ; coût : +1,4 s de latence médiane |
| Citations numérotées `[n]` | Demander au modèle d'écrire le nom de fichier | Exactitude des citations de 16 % à 64–76 % : un modèle 3B recopie mal les noms longs |
| Classifieur choisi par comparaison | TF-IDF + régression logistique imposé d'avance | Comparaison de 6 modèles sur 38 documents et 5 types (§3.2), dont un réseau de neurones entraîné de zéro en NumPy ; les embeddings déjà calculés pour le RAG donnent le meilleur macro-F1 (0,75) |
| Streamlit (appel direct des modules) | FastAPI + client web | Un seul processus, plus simple à conteneuriser ; limite : pas d'API réutilisable (§4) |
| Corpus d'évaluation fictif généré | Documents publics réels | Pages et faits connus à l'avance, aucune donnée personnelle, licence maîtrisée ; limite : moins représentatif (§4) |

---

## 3. Résultats mesurés

### 3.1 Questions-réponses (RAG)

**Protocole.** 30 questions de référence (14 factuelles, 4 limitées à un document, 4 multi-passages, 3 croisant deux documents, 5 sans réponse) sur 4 PDF fictifs FR/EN (14 pages). Les 7 PDF d'entraînement du classifieur sont ajoutés comme **distracteurs** (633 passages au total). Chaque question précise le document et la page attendus et les faits que la réponse doit contenir. Le banc d'essai utilise un index isolé et s'exécute en une commande (`python -m evaluation.run_rag`).

**Progression entre le MVP (L2) et la version finale (L3).**

| Indicateur | L2 (baseline) | L3 | Évolution |
|---|---|---|---|
| Exactitude globale (3 exécutions) | 90 % | **93–97 %** | +3 à +7 pts |
| Exactitude (questions avec réponse) | 88 % | **96 %** | +8 pts |
| Exactitude des citations (fichier et page) | 16 % | **64–76 %** | +48 à +60 pts |
| Refus à tort | 12 % | **0 %** | −12 pts |
| Abstentions correctes (questions sans réponse) | 100 % | 100 % | = |
| Questions croisant deux documents | 33 % | 67 % | +34 pts |
| Recall@5 (page attendue retrouvée) | 100 % | 100 % | = |
| Latence médiane / 95e centile | 4,5 s / 9,6 s | 5,9 s / 9,8–11,9 s | +1,4 s |

*Tableau 1 — Résultats sur les 30 questions (`results/eval/comparison_all_runs.md`).*

**Analyse des erreurs typiques.**

- **Contexte trop petit (q24, q23 en L2).** Avec 3 passages, un seul document occupait toutes les places : la seconde moitié d'une question croisée était introuvable. Corrigé en passant à 5 passages avec 3 maximum par document.
- **Recherche multilingue (q14 en L2).** Une question en anglais sur un document français : les notes de cours anglaises (distracteurs) étaient mieux classées que la bonne page française, rang 4–5, hors des 3 passages envoyés. Les 5 passages la récupèrent ; le modèle d'embeddings reste plus faible entre langues.
- **Format de citation non respecté.** Sur deux exécutions avec des passages identiques, l'exactitude des citations vaut 76 % puis 64 % : le modèle écrit parfois « page 4 du document … » au lieu du format demandé, ou cite une page voisine. C'est la principale faiblesse restante ; elle vient de la taille du modèle (3B).
- **Erreur restante (q24).** Le modèle donne la garantie (bonne réponse) mais répond par la date d'entrée en vigueur au lieu du numéro de version de la politique.
- **Questions générales.** « De quoi parle ce document ? » était refusée : aucun passage n'est assez proche d'une question aussi générale (distance 0,50–0,53 > 0,45). Le seuil ne s'applique désormais qu'aux recherches sur tous les documents, et ces questions lisent le document dans l'ordre.
- **Biais de mesure corrigé.** Deux refus corrects en français (« n'inclut pas », « ne contient aucun ») étaient comptés faux par notre détecteur. Le détecteur a été corrigé et **les deux exécutions recomptées avec les mêmes règles** : la baseline est inchangée.

### 3.2 Classification des documents

**Données.** 38 documents étiquetés, 5 types (académique 8, technique 8, administratif 8, juridique 8, commercial 6), en français et en anglais : les 7 documents de la première version et 31 PDF publics dont la source et la licence sont notées dans `data/training/labels.csv` (œuvres du gouvernement américain, articles PLOS sous CC BY, RFC, Licence Ouverte Etalab, CNIL).

**Protocole.** Chaque document est découpé en au plus 8 segments de ~2 000 caractères, pondérés pour que chaque document compte une fois. 8 documents (20 %, stratifiés) sont mis de côté pour le test final. Sur les 30 autres, validation croisée **groupée par document** (aucun segment d'un document de test vu à l'entraînement), 5 plis stratifiés répétés 3 fois. Un seuil « non classé » est calibré sur les confiances hors échantillon (0,46).

| Modèle | Macro-F1 (5 types) |
|---|---|
| Référence sans apprentissage (classe a priori) | 0,09 |
| TF-IDF + Naive Bayes | 0,60 |
| TF-IDF + régression logistique (modèle initial) | 0,62 |
| TF-IDF + SVM linéaire | 0,67 |
| TF-IDF + réseau de neurones écrit en NumPy, entraîné de zéro | 0,67 |
| **Embeddings nomic + régression logistique, C = 100 (retenu)** | **0,75** |

*Tableau 2 — Comparaison des modèles (`results/classifier/report.md`).*

**Analyse.** Jeu de test séparé : 8 documents sur 8 bien classés. Corpus d'exemple indépendant : 3 sur 4 (le manuel technique à 74 %, le cours à 57 %, le rapport trimestriel à 89 %) ; la politique de télétravail est prédite « juridique » au lieu d'« administratif ». Dans la première version, presque tous les imports étaient « non classés » : le classifieur ne connaissait que 3 types appris sur 7 documents, et la régularisation par défaut de la régression logistique (C = 1) donnait des probabilités presque uniformes (médiane 0,22 pour 5 types), sous le seuil. Avec C = 100, choisi en validation croisée sans toucher au jeu de test, elles redeviennent informatives (0,71 quand la prédiction est juste, 0,47 quand elle est fausse). Les erreurs restantes portent sur des types voisins : guide RGPD lu comme administratif, guide fiscal de création d'entreprise lu comme administratif, carrousels techniques lus comme académiques. Le réseau de neurones (`src/classifier/neural.py`, une couche cachée, rétropropagation et Adam écrits à la main) est le modèle que nous avons implémenté et entraîné de zéro ; il égale les modèles TF-IDF mais reste derrière les embeddings. Le score « F1 = 1,0 » de la première version venait d'une validation à 2 plis sur 7 documents et n'était pas significatif. À l'import, la page « Mes documents » affiche le type prédit, la confiance et le score de chaque type.

### 3.3 Qualité logicielle

94 tests automatisés (unitaires, intégration sur une vraie base ChromaDB avec embeddings simulés, interface avec Streamlit AppTest), couverture mesurée de 66 %, typage vérifié par mypy, lint par ruff. L'image Docker (1,2 Go) a été construite et testée : application saine, import d'un PDF et réponse correcte via Ollama. L'application se lance aussi par un double-clic (`DocuMind.bat` sous Windows, `DocuMind.command` sous macOS, `documind.sh` sous Linux) : `launcher.py` installe l'environnement, démarre Ollama, télécharge les modèles, entraîne le classifieur et ouvre l'application, accessible uniquement depuis la machine locale ; testé sur une copie neuve sous macOS, à valider sous Windows.

---

## 4. Limites et pistes d'amélioration

**Limites.**

1. **Données du classifieur** : 38 documents (6 à 8 par type) et un jeu de test de 8 documents seulement ; deux types homogènes (notes de conjoncture Insee, formulaires fiscaux américains), donc des scores probablement optimistes.
2. **Corpus d'évaluation** : fictif et court (4 documents) ; il valide le fonctionnement, pas la performance sur de longs documents professionnels.
3. **Citations** : 64–76 % selon l'exécution ; le modèle 3B ne suit pas toujours le format.
4. **Notation heuristique** : la vérification des faits et la détection des refus reposent sur des mots-clés ; toutes les réponses sont conservées pour relecture.
5. **PDF scannés, tableaux, figures** : non traités (pas d'OCR).
6. **Pas d'API** ni de gestion multi-utilisateur.

**Pistes, par priorité.**

| Priorité | Amélioration | Effet attendu |
|---|---|---|
| 1 | 15–25 documents publics par classe, jeu de test séparé | Classifieur fiable et mesurable |
| 2 | Vérification automatique des citations (le passage cité contient-il le fait ?) et nouvelle génération si non | Citations au-delà de 76 % sans changer de modèle |
| 3 | Recherche hybride (BM25 + vecteurs) | Noms propres, codes et nombres mieux retrouvés |
| 4 | Plusieurs exécutions de l'évaluation et moyenne ± écart | Mesure de la variabilité du modèle |
| 5 | API FastAPI | Intégration dans d'autres applications |
| 6 | OCR des PDF scannés | Couverture de plus de documents |

---

## 5. Organisation et contributions **[À compléter par l'équipe]**

| Membre | Contributions (commits, pull requests, revues) |
|---|---|
| Redouane Maamri | **[À compléter]** |
| Mouad Sekkoumi | **[À compléter]** |

Méthode de travail : une branche par tâche, pull request relue par l'autre membre, CI obligatoire avant fusion (voir `CONTRIBUTING.md`).

**Outils utilisés.** **[À compléter : outils et assistants utilisés pendant le projet, selon les règles du module]**

## Sources

- Ollama, `qwen2.5:3b`, `nomic-embed-text` — https://ollama.com
- ChromaDB — https://docs.trychroma.com
- scikit-learn — https://scikit-learn.org
- Streamlit — https://docs.streamlit.io
- Grille d'évaluation du projet, A. Larhlimi
