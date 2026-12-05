"""Tests for the double-click launcher (pure helpers only: no install, no network)."""

import socket
from pathlib import Path

import pytest

import launcher


def test_python_version_check():
    assert launcher.python_is_supported((3, 11))
    assert launcher.python_is_supported((3, 13, 1))
    assert not launcher.python_is_supported((3, 10))


def test_venv_python_path_per_system(tmp_path):
    assert launcher.venv_python(tmp_path, "Windows") == tmp_path / "Scripts" / "python.exe"
    assert launcher.venv_python(tmp_path, "Darwin") == tmp_path / "bin" / "python"


def test_requirements_stamp(tmp_path):
    requirements, stamp = tmp_path / "requirements.txt", tmp_path / "stamp"
    requirements.write_text("streamlit==1.0\n")
    assert not launcher.requirements_up_to_date(requirements, stamp)
    stamp.write_text(launcher.file_sha256(requirements))
    assert launcher.requirements_up_to_date(requirements, stamp)
    requirements.write_text("streamlit==2.0\n")  # changed requirements -> reinstall
    assert not launcher.requirements_up_to_date(requirements, stamp)


@pytest.mark.parametrize(("value", "expected"), [
    ("", "http://127.0.0.1:11434"),
    ("localhost", "http://localhost:11434"),
    ("0.0.0.0:11434", "http://127.0.0.1:11434"),
    ("http://ollama:11434/", "http://ollama:11434"),
])
def test_ollama_base_url(monkeypatch, value, expected):
    monkeypatch.setenv("OLLAMA_HOST", value)
    assert launcher.ollama_base_url() == expected


def test_model_installed_handles_latest_tag():
    installed = {"nomic-embed-text:latest", "qwen2.5:3b"}
    assert launcher.model_installed("nomic-embed-text", installed)
    assert launcher.model_installed("qwen2.5:3b", installed)
    assert not launcher.model_installed("qwen2.5:7b", installed)


def test_required_models_follow_app_settings(monkeypatch):
    monkeypatch.delenv("DOCUMIND_CHAT_MODEL", raising=False)
    monkeypatch.setenv("DOCUMIND_EMBED_MODEL", "custom-embed")
    assert launcher.required_models() == ["qwen2.5:3b", "custom-embed"]


def test_find_free_port_skips_busy_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as busy:
        busy.bind(("127.0.0.1", 0))
        port = busy.getsockname()[1]
        assert launcher.find_free_port(port, attempts=5) != port


def test_double_click_files_exist_and_call_the_launcher():
    root = Path(launcher.__file__).parent
    for name in ("DocuMind.command", "DocuMind.bat", "documind.sh"):
        assert "launcher.py" in (root / name).read_text()
    assert b"\r\n" in (root / "DocuMind.bat").read_bytes()  # Windows line endings
