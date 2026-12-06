# DocuMind AI — Préparation de la soutenance

**Format (grille) :** 20 minutes pour 2 étudiants = **12 min de présentation et démo + 8 min de questions**.
Démo **en direct sur l'application conteneurisée** (une démo enregistrée limite S2 à « Passable »).

| Critère | Points | Où on le gagne |
|---|---|---|
| S1 Problème et architecture | 4 | Diapos 2–4 |
| S2 Démonstration | 6 | Démo en direct (5 min) |
| S3 Résultats et regard critique | 4 | Diapos 6–9 |
| S4 Réponses aux questions | 5 | **Individuel** : chacun répond seul à au moins une question |
| S5 Forme et temps | 1 | Tenir 12 min, diapos lisibles |

---

## 1. Plan des diapositives (≈ 12 diapos)

| # | Diapo | Contenu | Orateur | Durée |
|---|---|---|---|---|
| 1 | Titre | DocuMind AI — assistant documentaire local. Noms, module, date | Redouane | 0:15 |
| 2 | Le problème | Retrouver une info dans plusieurs PDF est lent ; la recherche par mots-clés échoue. Utilisateurs : étudiants, enseignants, professionnels. Contrainte : **local, gratuit, documents privés** | Redouane | 0:45 |
| 3 | Ce qu'on a livré | Les 2 fonctions : **classer** les PDF par type, **répondre** avec fichier et page. Tableau cadrage → livré (F1–F4, 30 questions au lieu de 20, classifieur ajouté, FastAPI non fait et pourquoi) | Mouad | 0:45 |
| 4 | Architecture | Schéma du README + parcours d'une question en 5 étapes : vectorisation → 15 candidats → top-5 (max 3/document) → seuil de pertinence → LLM avec citations numérotées | Redouane | 1:15 |
| 5 | **Démo en direct** | Voir §2 | Les deux | 5:00 |
| 6 | Évaluation : protocole | 30 questions (5 types), corpus fictif FR/EN + 7 distracteurs (633 passages), page attendue connue, une commande pour tout relancer | Mouad | 0:45 |
| 7 | Résultats L2 → L3 | Exactitude 90 → **93–97 %** (3 exécutions) ; citations 16 → **64–76 %** ; refus à tort 12 → **0 %** ; questions croisées 33 → 67 % ; latence 4,5 → 5,9 s | Mouad | 1:00 |
| 8 | Choix comparés | Préfixes nomic **testés et rejetés** (Recall@5 100 → 96 %) ; cosinus = L2 ; 5 passages au lieu de 3 ; citations numérotées | Redouane | 0:45 |
| 9 | Classifieur | Données : 7 → **38 documents publics, 5 types**, source et licence pour chacun ; 6 modèles comparés en validation croisée groupée : embeddings 0,75, réseau de neurones NumPy entraîné de zéro 0,67, référence 0,09 ; **jeu de test séparé 8/8**, corpus d'exemple 3/4 ; avant, tout était « non classé » (probabilités presque uniformes, C = 1 → C = 100) | Mouad | 0:45 |
| 10 | Qualité et déploiement | 94 tests, couverture 66 %, mypy, ruff ; double-clic (DocuMind.bat / .command) ou Docker en une commande ; CI GitHub Actions | Mouad | 0:30 |
| 11 | Limites et suite | Citations variables (modèle 3B), corpus fictif, peu de données classifieur, pas d'OCR ni d'API. Pistes classées par priorité | Redouane | 0:45 |
| 12 | Organisation | Branches + pull requests relues par l'autre, répartition des tâches. Merci — questions | Les deux | 0:15 |

**Conseils de forme :** une idée par diapo, les chiffres en gros, pas de code sur les diapos (sauf une commande), le schéma d'architecture lisible depuis le fond de la salle.

---

## 2. Script de la démo (5 minutes)

### Avant l'arrivée du jury (15 min avant)

```bash
# Ollama natif (plus rapide sur Mac), puis l'application conteneurisée
OLLAMA_HOST=http://host.docker.internal:11434 docker compose up --build --no-deps -d app
# Index d'évaluation, une seule fois (≈ 9 min) : la démo le réutilise ensuite (≈ 15 s)
docker compose exec app python -m evaluation.run_rag --sample 1
```

L'image reprend le classifieur entraîné sur le Mac (`models/document_classifier.joblib`,
modèle embeddings, F1 0,75). Sans ce fichier, Docker entraîne le modèle TF-IDF, moins sûr :
les quatre PDF de démo sortent alors « Uncategorized ».

1. Ouvrir http://localhost:8501 et **réinitialiser** : supprimer les documents de test dans « My documents ».
2. **Préchauffer le modèle** : poser une question quelconque (la première réponse est lente), puis « New chat ».
3. Préparer un PDF à importer en direct (ex. `data/sample/aquasense_manual_en.pdf`) dans un dossier facile d'accès.
4. Ouvrir un terminal dans le dossier du projet (pour la commande d'évaluation).
5. Ouvrir les pages techniques dans des onglets : http://localhost:8501/evaluation et http://localhost:8501/classifier.

### Déroulé

| Temps | Action | Ce qu'on dit |
|---|---|---|
| 0:00 | Montrer le terminal : `docker compose ps` | « L'application tourne dans Docker, lancée en une commande. » |
| 0:20 | **My documents** → importer `aquasense_manual_en.pdf` | « Le fichier est vérifié, puis notre classifieur prédit son type : Technique, 74 % de confiance, avec le score de chaque type. Ensuite il est indexé page par page. » |
| 0:50 | Cliquer **Try with examples** (ou importer les 3 autres PDF) | « Quatre documents en français et en anglais. » |
| 1:10 | **Ask** : « What is the replacement part number of the AquaSense membrane? » → ouvrir **Sources** | « La réponse cite le fichier et la page ; on peut vérifier le passage. » |
| 1:50 | « Combien de jours de télétravail par semaine sont autorisés chez Atlas Conseil ? » | « Question en français, réponse dans la langue de la question. » |
| 2:30 | « What is the price of the AquaSense 300? » | « L'information n'existe pas : l'assistant le dit au lieu d'inventer. » |
| 3:00 | Choisir un document dans **Search in** → « De quoi parle ce document ? » | « Sur un document choisi, il lit le document dans l'ordre pour le résumer. » |
| 3:40 | **My documents** : corriger le type de la politique de télétravail (prédite « Juridique » au lieu d'« Administratif »), montrer le filtre par type dans Ask | « Le modèle se trompe sur des types voisins ; l'utilisateur corrige en un clic. Sous le seuil de confiance, il dit « non classé » plutôt que d'inventer. » |
| 4:10 | Terminal : `docker compose exec app python -m evaluation.run_rag --sample 3 --skip-index --seed 2` (ou onglet **/evaluation**) | « Trois cas du jeu de test tirés au hasard, avec le résultat attendu. » |
| 5:00 | Retour aux diapos | |

### Plan B

| Problème | Réaction |
|---|---|
| Réponse lente (> 15 s) | Continuer à parler du schéma pendant la génération ; ne pas relancer |
| Ollama ne répond pas | `ollama serve` dans un terminal ; le bandeau de l'application l'indique en clair |
| Docker ne démarre pas | Double-cliquer sur `DocuMind.command` (ou `DocuMind.bat` sous Windows) : même application, sans Docker |
| Le lanceur échoue aussi | Lancer `streamlit run app.py` en local (moins bien noté que Docker, mieux qu'aucune démo) |
| Mauvaise réponse en direct | L'assumer : « c'est l'erreur de citation mesurée à 64–76 % ; voici pourquoi » — c'est du regard critique (S3) |
| `--sample 3` trop long | Montrer la page **/evaluation** à la place |

**Ne pas utiliser de démo enregistrée** sauf panne totale (S2 plafonné à « Passable »). Garder des captures d'écran en dernier recours.

---

## 3. Questions probables du jury

Chacun doit pouvoir répondre seul. Le nom indique qui prépare la réponse en priorité ; **l'autre doit aussi la connaître**.

### Architecture et RAG — Redouane

| Question | Réponse courte |
|---|---|
| Pourquoi un LLM local plutôt qu'une API ? | Gratuit, documents privés jamais envoyés à un tiers, fonctionne hors ligne. `qwen2.5:3b` tient en 1,9 Go. |
| Pourquoi 1 000 caractères avec 150 de chevauchement ? | Un passage contient une idée complète ; le chevauchement évite de couper une phrase utile. Avec 5 passages, le contexte reste dans les 4 096 jetons du modèle. |
| Comment évitez-vous les hallucinations ? | Le modèle ne reçoit que les passages, doit citer `[n]`, et le prompt l'oblige à dire si l'information manque. En plus, un seuil de distance refuse sans appeler le LLM quand rien n'est pertinent. Mesure : 100 % d'abstentions correctes, 0 % de refus à tort. |
| Pourquoi un seuil à 0,45 ? | Calibré sur le jeu de test : questions avec réponse ≤ 0,37, question hors sujet 0,56. Il ne s'applique qu'aux recherches sur tous les documents (sinon il bloquait les questions de synthèse). |
| Pourquoi 5 passages et max. 3 par document ? | Avec 3, une question sur deux documents perdait le second : 33 % → 67 %. Coût : +1,4 s. |
| Vous avez rejeté les préfixes recommandés par nomic, pourquoi ? | On les a mesurés : Recall@5 passe de 100 % à 96 % sur notre jeu de test. On garde ce qui est mesuré, pas ce qui est recommandé. |
| Que se passe-t-il avec un très long document ? | Recherche des 5 passages pertinents ; pour une synthèse, budget de 9 000 caractères et une note indique jusqu'à quelle page la réponse couvre. |
| Et une injection de prompt dans un PDF ? | Testé avec une note piégée (`python -m evaluation.injection_test`) : avec le seul prompt, 2 cas sur 4 résistés (le modèle a donné le faux mot de passe). Nous avons ajouté un filtre qui retire les phrases adressées à l'IA avant le modèle : 4 sur 4. C'est une heuristique : une injection formulée autrement peut passer. |

### Évaluation, données et déploiement — Mouad

| Question | Réponse courte |
|---|---|
| Comment mesurez-vous la qualité ? | 30 questions avec document, page et faits attendus ; Recall@k, exactitude, citations, abstentions, latence. Une commande relance tout. |
| Pourquoi un corpus fictif ? | Faits et pages connus à l'avance, pas de données personnelles, licence maîtrisée (alternative de repli prévue au cadrage). Limite : moins représentatif. |
| Comment savez-vous qu'une réponse est correcte ? | Mots-clés attendus (avec variantes FR/EN) ; c'est une heuristique, donc toutes les réponses sont sauvegardées et relues. On a d'ailleurs corrigé deux faux négatifs du détecteur. |
| Pourquoi les citations varient entre 64 et 76 % ? | Même passages, deux exécutions : le modèle 3B ne respecte pas toujours le format. Piste : vérifier automatiquement le passage cité. |
| Vous deviez entraîner un modèle vous-mêmes : qu'avez-vous entraîné ? | Le LLM et les embeddings sont pré-entraînés : nous les utilisons. Nous entraînons le classifieur de types de documents sur 38 documents publics (6 modèles comparés, 0,75 en validation croisée, 8/8 sur le jeu de test), dont un réseau de neurones écrit et entraîné de zéro en NumPy : forward, rétropropagation, Adam, gradient vérifié par différences finies. Entraîner un LLM de zéro est hors de portée d'un portable de 8 Go. |
| Le classifieur annonçait F1 = 1,0 : qu'est-ce qui a changé ? | Ce score venait de 2 plis sur 7 documents. Avec une validation groupée par document, le même modèle fait 0,72. Depuis, le jeu est passé à 38 documents et 5 types : 0,75 en validation croisée et 8/8 sur un jeu de test séparé. |
| Qu'est-ce qu'une fuite de données ici ? | Des segments d'un même document dans l'entraînement et le test. On groupe la validation par document pour l'éviter. |
| Comment l'application se lance-t-elle sur une autre machine ? | `docker compose up --build` : Ollama, téléchargement des modèles, application. Testé sur [machine de Mouad]. |
| Que vérifie la CI ? | Lint (ruff), typage (mypy), 94 tests avec couverture, construction de l'image Docker et test de santé. |

### Regard critique — les deux

| Question | Réponse courte |
|---|---|
| Quelle est la principale limite ? | La fiabilité des citations du modèle 3B (64–76 %) et un jeu de classification encore petit : 38 documents, un test de 8, deux types homogènes. |
| D'où viennent les documents d'entraînement ? | 31 PDF publics ajoutés aux 7 de départ : œuvres du gouvernement américain (IRS, NIST, Cour suprême), articles PLOS sous CC BY, RFC, guides sous Licence Ouverte (ANSSI, Insee, impots.gouv), CNIL. Source et licence de chacun dans `data/training/labels.csv`. |
| Pourquoi tout était « non classé » avant ? | Le modèle ne connaissait que 3 types appris sur 7 documents, et la régression logistique trop régularisée (C = 1) donnait des probabilités presque uniformes, sous le seuil. Avec C = 100, choisi en validation croisée, elles sont informatives : 0,71 quand c'est juste, 0,47 quand c'est faux. |
| Que feriez-vous avec deux semaines de plus ? | Jeu de données réel, vérification automatique des citations, recherche hybride BM25 + vecteurs, API FastAPI. |
| Pourquoi pas FastAPI comme prévu ? | Priorité à l'évaluation, Docker et CI ; Streamlit appelle directement les modules. Écart expliqué dans le compte rendu. |
| Qui a fait quoi ? | Répondre avec les pull requests et les fiches de suivi ; doit être cohérent avec GitHub. |

---

## 4. Liste de contrôle la veille

- [ ] Toutes les pull requests fusionnées dans `main`, CI verte
- [ ] Clone propre + `docker compose up --build` testé sur une machine qui n'a jamais lancé le projet
- [ ] Compte rendu, fiches de suivi et diapos dans le dépôt (**48 h avant**)
- [ ] Répétition complète chronométrée (12 min) au moins une fois
- [ ] Chacun a répondu à voix haute aux questions des deux sections
- [ ] Captures d'écran de secours
