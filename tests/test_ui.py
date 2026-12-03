"""Smoke tests of every page with Streamlit's AppTest (Ollama mocked)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.documind import registry
from ui import components

ROOT = Path(__file__).resolve().parents[1]

PAGES = ["ui/assistant.py", "ui/library.py", "ui/classifier_page.py", "ui/evaluation.py"]


@pytest.fixture(autouse=True)
def offline_ollama(monkeypatch):
    monkeypatch.setattr(components.ollama, "list", lambda: (_ for _ in ()).throw(ConnectionError()))
    components.ollama_status.clear()


def run_page(path: str) -> AppTest:
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
    app.run()
    if path != PAGES[0]:
        app.switch_page(path)
        app.run()
    return app


@pytest.mark.parametrize("page", PAGES)
def test_every_page_renders_without_exception(page):
    app = run_page(page)
    assert not app.exception, app.exception


def test_sidebar_reports_ollama_offline():
    app = run_page(PAGES[0])
    assert any("not reachable" in e.value for e in app.sidebar.error)


def test_assistant_shows_empty_state_without_documents():
    for record in registry.list_documents():
        registry.delete(record.filename)
    app = run_page(PAGES[0])
    assert any(b.label == "Load demo documents" for b in app.button)


def test_evaluation_page_shows_measured_accuracy():
    app = run_page("ui/evaluation.py")
    labels = [m.label for m in app.metric]
    assert "Overall accuracy" in labels and "Citation accuracy" in labels
