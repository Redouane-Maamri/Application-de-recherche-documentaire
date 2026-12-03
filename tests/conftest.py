"""Test isolation: every test runs on temporary data folders.

These variables are set before any ``src`` module is imported, so the real
index (chroma_db/), registry, uploaded documents and logs are never touched.
"""

import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="documind-tests-")
os.environ["DOCUMIND_CHROMA_PATH"] = os.path.join(_TMP, "chroma")
os.environ["DOCUMIND_COLLECTION"] = "documind_tests"
os.environ["DOCUMIND_DOCUMENTS_DIR"] = os.path.join(_TMP, "documents")
os.environ["DOCUMIND_LOG_DIR"] = os.path.join(_TMP, "logs")
