# DocuMind AI

### Local Intelligent Document Research Assistant

DocuMind AI helps users organize, classify, search and understand PDF documents. It combines a
**document-type classifier** with **Retrieval-Augmented Generation (RAG)**: every answer is grounded in
the uploaded documents and cites the exact file and page. Everything runs locally with Ollama — no
paid API, and documents never leave the machine.

[![CI](https://github.com/Redouane-Maamri/Application-de-recherche-documentaire/actions/workflows/ci.yml/badge.svg)](https://github.com/Redouane-Maamri/Application-de-recherche-documentaire/actions/workflows/ci.yml)

## Features

The interface has two pages, designed for non-technical users:

| Page | What the user can do |
|---|---|
| **Ask** | Ask questions in French or English; the answer appears live and lists its **sources** (file and page, with the passage); restrict the search to some documents or document types; DocuMind says so when the answer is not in the documents |
| **My documents** | Add PDFs (checked automatically: PDF only, 25 MB max, duplicates refused); each document is **sorted by type** (academic, technical, business, administrative, legal, or uncategorized); search, change a type, delete |

Behind the interface: grounded answers with citations, a relevance threshold before calling the LLM,
a prompt-injection filter that removes sentences addressed to the AI (tested: 4/4 hidden instructions resisted), and a JSONL audit log of every question,
upload, correction and deletion.

**Verified answers (sentence-level proof).** Most RAG assistants show a source but never check that
it says what the answer says. DocuMind checks every sentence of the answer against the passage it cites
(`src/verification.py`): the meaning must match (cosine similarity of `nomic-embed-text` embeddings,
≥ 0.75) and every number, date or code of the sentence must appear in that passage. Under each answer a
badge shows "3/3 sentences verified"; the details give, for each sentence, the exact source sentence and
page, or flag it as *proof on another page* (wrong citation), *partly supported* or *not found in the
source* (with the missing value). It reuses the local embedding model and adds about 0.6 s per answer.

For the project defence, two technical pages are kept out of the menu but reachable by URL:
`/classifier` (model comparison, confusion matrix, training data, retraining, index maintenance) and
`/evaluation` (measured RAG results and run comparison).

## Quick start

### Easiest — double-click

Install two free programs once: [Python 3.11+](https://www.python.org/downloads/) (on Windows, tick
**Add python.exe to PATH**) and [Ollama](https://ollama.com/download). Then download the project
(**Code → Download ZIP** on GitHub, unzip it) and double-click:

| System | File to open |
|---|---|
| Windows | `DocuMind.bat` |
| macOS | `DocuMind.command` (the file is not signed: the first time, right-click → **Open** → **Open**; on macOS 15+, **System Settings → Privacy & Security → Open Anyway**) |
| Linux | `./documind.sh` in a terminal |

The first start needs internet and takes about 10 minutes: it installs the Python packages, downloads
the two models (~2.2 GB) and trains the classifier. Later starts take a few seconds and work offline.
The app opens in the browser; keep the black window open while using it and close it to stop.
If something is missing, the window says what and opens the download page.
Everything is done by [`launcher.py`](launcher.py) (`python launcher.py --check` prepares without starting).

### Option A — Docker (one command)

```bash
docker compose up --build
```

Open <http://localhost:8501>. The first start pulls `qwen2.5:3b` (~1.9 GB) and `nomic-embed-text`
(~270 MB) into a persistent volume. Then click **Try with examples** on the Ask page.

On macOS, Docker cannot use the Apple GPU, so generation is faster with the native Ollama app:

```bash
OLLAMA_HOST=http://host.docker.internal:11434 docker compose up --build --no-deps app
```

### Option B — Local Python

Requirements: Python 3.11 and [Ollama](https://ollama.com).

```bash
ollama pull qwen2.5:3b && ollama pull nomic-embed-text
python3.11 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python -m src.classifier.train        # builds models/document_classifier.joblib
streamlit run app.py
```

Generated files (`chroma_db/`, `models/*.joblib`, `logs/`) and uploaded documents (`data/documents/`)
stay local and are never committed. **Never commit personal documents.**

## Architecture

```mermaid
flowchart LR
    U[User] --> UI[Streamlit UI<br/>Assistant · Library · Classifier · Evaluation]

    subgraph Ingestion
        UI -->|PDF| V[Validation<br/>type, size, pages, SHA-256]
        V --> X[pypdf text extraction<br/>page by page]
        X --> C[Classifier<br/>segments → model → category or uncertain]
        X --> K[Chunking<br/>1000 chars, overlap 150]
        K --> E1[nomic-embed-text<br/>via Ollama]
    end

    E1 --> DB[(ChromaDB<br/>cosine · chunks + source, page, category)]
    C --> R[(SQLite registry<br/>documents, categories)]
    C -.category.-> DB

    subgraph Question answering
        UI -->|question + filters| E2[Question embedding]
        E2 --> S[Top-5 of 15 candidates<br/>max 3 per document]
        DB --> S
        S --> G{Best distance<br/>≤ 0.45?}
        G -->|no| NF[Not found in documents]
        G -->|yes| P[Numbered context<br/>9,000-char budget]
        P --> L[qwen2.5:3b via Ollama<br/>streaming]
        L --> CI[Citations n → file + page]
    end

    CI --> UI
    NF --> UI
    UI --> LOG[(Audit log<br/>logs/*.jsonl)]
```

**Path of a question:** the question is embedded with `nomic-embed-text`; ChromaDB returns 15 candidate
chunks (restricted to the selected documents/categories), of which the 5 best are kept with at most 3
per document. If even the best chunk is too far (cosine distance > 0.45), DocuMind answers "not found"
without calling the LLM. Otherwise the chunks are numbered `[1]…[5]` inside a `<documents>` block,
`qwen2.5:3b` answers citing those numbers, and the numbers are replaced by `[Source: file, page N]`.

## Measured results

### Question answering (30 reference questions)

Fictional FR/EN corpus (4 PDFs, 14 pages) plus 7 distractor PDFs, 633 chunks. Full reports:
[baseline](results/eval/baseline.md) · [after improvements](results/eval/after_guardrails.md) ·
[comparison](results/eval/comparison_baseline_vs_guardrails.md).

| Metric | Baseline | Current | Change |
|---|---|---|---|
| Overall accuracy (3 runs) | 90% | **93–97%** | +3 to +7 pts |
| Answer accuracy (answerable questions) | 88% | **92–96%** | +4 to +8 pts |
| Citation accuracy (correct file and page) | 16% | **64–76%** | +48 to +60 pts |
| False refusals | 12% | **0%** | −12 pts |
| Correct abstentions (unanswerable questions) | 100% | 100% | = |
| Cross-document questions | 33% | 67% | +34 pts |
| Recall@5 (expected page retrieved) | 100% | 100% | = |
| Median / p95 latency | 4.5 s / 9.6 s | 5.9 s / 11.9 s | +1.4 s (5 passages instead of 3) |

What changed and why is documented with ablation runs (`results/eval/ablation_*.md`): sending 5
passages instead of 3 fixed cross-document questions; numbered citations raised citation accuracy;
citation accuracy varies between runs (76% and 64% on two runs with identical retrieved passages: the 3B model does not always follow the citation format); nomic task prefixes were tested and **rejected** (Recall@5 100% → 96%); cosine vs L2 gives identical
rankings (normalized embeddings).

### Answer verification (same 30 questions)

[Run report](results/eval/verification.md). On the 24 answered questions whose answer was checked:
**6 of 7 answers with a wrong citation were flagged**, **0 of 16 correct answers were flagged** (no false
alarm), both wrong answers were flagged, and 82% of the 39 sentences were verified. The thresholds were
calibrated on these same questions, so the figures are optimistic until measured on new questions.

### Document classifier

[Full report](results/classifier/report.md). **38 labelled documents, 5 types** (academic 8, technical 8,
administrative 8, legal 8, business 6), in French and English: 7 from the first version and 31 public PDFs
with their source and licence in [`data/training/labels.csv`](data/training/labels.csv) (US government works,
PLOS articles under CC BY, RFCs, Etalab Licence Ouverte, CNIL). 8 documents are held out for the final test;
the 30 others are used for grouped 5-fold cross-validation repeated 3 times:

| Model | Macro-F1 (5 types) |
|---|---|
| Baseline (class prior, no learning) | 0.09 |
| TF-IDF + Complement Naive Bayes | 0.60 |
| TF-IDF + Logistic Regression | 0.62 |
| TF-IDF + Linear SVM | 0.67 |
| TF-IDF + neural network written in NumPy, trained from scratch | 0.67 |
| **nomic embeddings + Logistic Regression, C=100 (selected)** | **0.75** |

- **Held-out test set** (8 documents never used for training or model choice): 8/8 correct.
- **Independent sample corpus** (4 documents): 3/4 correct (technical 74 %, academic 57 %, business 89 %
  confidence); the HR teleworking policy is predicted *legal* instead of *administrative*.
- **Why uploads used to be "Uncategorized"**: the first version knew only 3 types from 7 documents, and the
  logistic regression's default regularisation (C=1) kept its probabilities almost uniform (median 0.22 for
  5 types), below the uncertainty threshold. With C=100 they are meaningful (0.71 when right, 0.47 when wrong);
  threshold 0.46.
- The neural network (`src/classifier/neural.py`: one hidden layer, hand-written backpropagation and Adam,
  gradient checked in the tests) is the model the team implemented and trained from scratch; it is competitive
  with the TF-IDF models but below the embeddings.
- The first version's "F1 = 1.0" came from 2-fold cross-validation on 7 documents and was not meaningful.

On upload, the **My documents** page shows the predicted type, its confidence and the score of every type.

## Project deliverables

| Deliverable | File |
|---|---|
| Written report (PDF, 19 pages) | [docs/rapport/DocuMind_AI_Rapport.pdf](docs/rapport/DocuMind_AI_Rapport.pdf) |
| Defence slides | [docs/soutenance/DocuMind_AI_Soutenance.pptx](docs/soutenance/DocuMind_AI_Soutenance.pptx) |
| Defence preparation (demo script, questions) | [docs/soutenance.md](docs/soutenance.md) |
| Weekly reports | [docs/suivi/](docs/suivi/) and `fiche-semaine-1-*.md` |
| Evaluation results | [results/eval/](results/eval/) · [results/classifier/report.md](results/classifier/report.md) |

## Evaluation methodology

**RAG** — `data/eval/questions.jsonl` holds 30 questions (14 factual, 4 filtered to one document,
4 multi-passage, 3 cross-document, 5 unanswerable) with the expected document/page and the facts the
answer must contain. The corpus is generated from Markdown (`scripts/build_sample_corpus.py`) so every
fact has a known page. The harness uses its own index (`chroma_eval/`).

```bash
python -m evaluation.run_rag --tag mytest           # full run → results/eval/mytest.{json,md}
python -m evaluation.run_rag --retrieval-only       # retrieval metrics only (no LLM)
python -m evaluation.run_rag --sample 3             # 3 random cases, printed (live demo)
python -m evaluation.run_rag --sample 3 --skip-index  # same, reusing the index (seconds)
python -m evaluation.compare baseline mytest        # side-by-side table
python -m evaluation.injection_test               # prompt-injection test (hidden instructions in a PDF)
```

Fact matching and refusal detection are keyword heuristics; all answers are stored in the JSON reports
for manual review.

**Classifier** — each document is split into ≤ 8 segments of ~2,000 characters, weighted so that every
document counts once. Cross-validation is **grouped by document** (no segment of a test document is
seen in training): leave-one-document-out below 5 documents per class, stratified group 5-fold × 3
above, plus a 20% held-out test set from 30 documents. The "uncertain" threshold is the 10th percentile
of the confidence of correct out-of-fold predictions. A retrained model replaces the current one only
if its macro-F1 does not drop by more than 0.02.

```bash
python -m src.classifier.add_document file.pdf technical --language en \
    --source-url https://... --license "CC BY 4.0"
python -m src.classifier.train            # compare models, write results/classifier/report.md
```

## Project structure

```
app.py                     Streamlit entry point (navigation)
ui/                        Pages: assistant (Ask), library (My documents), hidden classifier and evaluation pages
src/
  documind/config.py       All settings, from environment variables (see .env.example)
  documind/registry.py     SQLite registry of indexed documents
  documind/audit.py        JSONL audit log
  pipeline.py              Validation, ingestion, upload / delete / recategorize / rebuild
  ingest.py                PDF extraction and chunking
  vector_store.py          Embeddings, ChromaDB storage, filtered retrieval
  rag.py                   Context building, generation, citations, abstention
  classifier/              dataset, models, train, predict, add_document
evaluation/                RAG evaluation harness, metrics, comparison
scripts/                   Sample corpus builder
data/sample/               Fictional demo/evaluation PDFs (+ Markdown sources)
data/eval/                 Reference questions
data/training/             Classifier training PDFs and labels.csv (public documents only)
results/                   Evaluation and classifier reports (versioned)
tests/                     Unit, integration and UI tests (Ollama mocked)
```

## Quality

```bash
ruff check .          # lint
mypy                  # type checking
pytest --cov          # 94 tests: unit, integration (real ChromaDB, fake embeddings), UI (AppTest)
```

The same checks, a Docker build and a container health check run in GitHub Actions on every push and
pull request. Tests run on temporary folders (`tests/conftest.py`) and never touch local data.

## Configuration

Every setting has a default and can be overridden with an environment variable — see
[.env.example](.env.example) (models, Ollama host, chunking, top-k, abstention threshold, upload limits,
paths).

## Limitations

- **Classifier data**: 38 documents (6–8 per type); the held-out set has only 8 documents, and two types are
  homogeneous (business is mostly INSEE outlook notes, administrative mostly US tax forms), so scores are
  probably optimistic. Neighbouring types are confused (a GDPR guide read as administrative).
- **Evaluation corpus**: synthetic and small (4 documents); results validate the pipeline, not real-world
  performance on long professional documents.
- **One remaining RAG failure** (q24): the model answers one half of a two-document question.
- **Run-to-run variation**: the model's citation format is not always followed (64–76%).
- **Heuristic scoring**: fact matching and refusal detection use keywords.
- **Scanned PDFs** are rejected (no OCR); tables and figures are read as plain text.
- **Latency**: 5–12 s per answer on a laptop CPU/GPU with a 3B model.
- **Single user**: no authentication (out of scope, local application).

## Team

| Member | GitHub | Responsibility |
|---|---|---|
| Redouane Maamri | [@Redouane-Maamri](https://github.com/Redouane-Maamri) | AI and Backend Engineering |
| Mouad Sekkoumi | [@mouadsekkoumi](https://github.com/mouadsekkoumi) | Evaluation and Application Engineering |

**Workflow**: one branch per feature (`feat/...`), pull request reviewed by the other member before
merging into `main`, CI must be green, no force-push, no generated or personal files in Git.
See [CONTRIBUTING.md](CONTRIBUTING.md) for the step-by-step workflow and the remaining tasks.

## Project information

- **Project:** DocuMind AI — **Institution:** EMSI — **Duration:** 3 weeks
- **Type:** Machine Learning and Retrieval-Augmented Generation

Academic project developed for educational purposes.
