# DocuMind AI

### Local Intelligent Document Research Assistant

DocuMind AI is a document intelligence application designed to help users organize, classify, search and understand PDF documents using Machine Learning and Retrieval-Augmented Generation (RAG).

The application combines document classification with semantic retrieval and local Large Language Model inference to provide contextual answers grounded in uploaded documents.

## Project Objectives

- Automatically extract and process text from PDF documents.
- Classify documents into predefined categories using Machine Learning.
- Generate semantic embeddings and index document chunks.
- Retrieve relevant passages based on user questions.
- Generate contextual answers with document and page references.
- Run AI inference locally without relying on paid external AI APIs.

## Core Features

### 1. Document Processing
- PDF text extraction.
- Text cleaning and chunking.
- Document ingestion pipeline.

### 2. Document Classification
- TF-IDF feature extraction.
- Logistic Regression classification.
- Document categories: Academic, Technical, Business, Administrative and Legal.

### 3. Retrieval-Augmented Generation
- Local embeddings using Nomic Embed Text.
- Vector storage and semantic retrieval with ChromaDB.
- Answer generation using Qwen 2.5 3B through Ollama.
- Source-grounded answers with document references.

### 4. User Interface
- PDF upload.
- Document interaction.
- Question answering through a Streamlit application.

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Machine Learning | Scikit-learn |
| Text extraction | PyPDF |
| Embeddings | Nomic Embed Text |
| Vector database | ChromaDB |
| Local LLM | Qwen 2.5 3B |
| Model runtime | Ollama |
| User interface | Streamlit |
| Testing | Pytest |

FastAPI, automated CI and additional quality controls are planned development milestones.

## Installation and Usage

Requirements: Python 3.11 and [Ollama](https://ollama.com) running locally.

```bash
# 1. Pull the local models
ollama pull qwen2.5:3b
ollama pull nomic-embed-text

# 2. Create the environment and install pinned dependencies
python3.11 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 3. Build the classifier (dataset + model are generated, not versioned)
python -m src.classifier.preprocessing
python -m src.classifier.train

# 4. Run the tests and start the application
python -m pytest
streamlit run app.py
```

Generated files (`chroma_db/`, `models/*.joblib`, `data/training/processed_documents.csv`) and uploaded documents (`data/documents/`) are local only and are not committed. Never commit personal documents.

## Evaluation

DocuMind is evaluated on a reproducible test set:

- **Sample corpus** — 4 synthetic, fictional PDFs (FR/EN, 14 pages) in `data/sample/`, generated from Markdown so every fact has a known page. See [data/sample/README.md](data/sample/README.md).
- **Golden questions** — 30 questions in `data/eval/questions.jsonl`: factual (14), filtered to one document (4), multi-passage (4), cross-document (3) and unanswerable (5), each with the expected document/page and the facts the answer must contain.
- **Distractors** — the training PDFs are indexed too, so retrieval has to pick the right passages among ~630 chunks.

```bash
python -m evaluation.run_rag --tag baseline      # full run → results/eval/baseline.{json,md}
python -m evaluation.run_rag --retrieval-only    # retrieval metrics only, no LLM (fast)
python -m evaluation.run_rag --sample 3          # 3 random cases, printed (live demo)
python -m evaluation.run_rag --tag baseline --rescore   # re-apply metrics to saved answers, no LLM
```

The harness uses its own Chroma index (`chroma_eval/`); the application database is never touched.

| Metric | Definition |
|---|---|
| Recall@k | Share of expected (document, page) locations found in the top-k retrieved chunks |
| MRR | Mean of 1 / rank of the first relevant chunk |
| Answer accuracy | Answerable questions whose answer contains every expected fact, without refusing |
| Citation accuracy | Answers that cite an expected `[Source: file, page N]` |
| False refusals | Answerable questions the model refused to answer |
| Correct abstentions | Unanswerable questions where the model said the information is not available |
| Latency | Wall-clock time of `answer_question` (retrieval + generation) |

Fact matching and refusal detection are keyword heuristics; every answer is stored in the JSON report for manual review.

## Project Architecture

The application is organized around two complementary processing components:

- **Document Classification:** predicts the category of an uploaded document.
- **RAG Pipeline:** retrieves relevant document passages and generates answers grounded in their content.

Both components contribute to the document research workflow.

## Team Members

| Member | GitHub | Responsibility |
|---|---|---|
| Redouane Maamri | [@redouanemaamri](https://github.com/redouanemaamri) | AI and Backend Engineering |
| Mouad Sekoumi | [@mouadsekkoumi](https://github.com/mouadsekkoumi) | Evaluation and Application Engineering |

## Project Information

- **Project:** DocuMind AI
- **Institution:** EMSI
- **Project duration:** 3 weeks
- **Project type:** Machine Learning and Retrieval-Augmented Generation

**Catalogue number:** To be completed according to the official project catalogue.

## Development Status

The initial PDF ingestion, local RAG pipeline, Streamlit interface and document classification components have been developed.

The project is being progressively improved through a structured three-week development plan covering API development, evaluation, testing, continuous integration and documentation.

## License

Academic project developed for educational purposes.
