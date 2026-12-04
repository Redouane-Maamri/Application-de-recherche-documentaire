# DocuMind AI — Streamlit application image.
# The LLM and embedding models run in Ollama (separate service or the host).
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Train the classifier at build time from the versioned training PDFs,
# so the image is self-contained and reproducible. Ollama is not available
# during the build, so the TF-IDF models are used (no embedding candidate).
RUN python -m src.classifier.preprocessing \
    && python -m src.classifier.train --no-embeddings

RUN useradd --create-home --uid 1000 documind \
    && mkdir -p chroma_db data/documents logs \
    && chown -R documind:documind /app
USER documind

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"

CMD ["streamlit", "run", "app.py", \
     "--server.address=0.0.0.0", "--server.port=8501", \
     "--server.headless=true", "--server.maxUploadSize=25", \
     "--browser.gatherUsageStats=false"]
