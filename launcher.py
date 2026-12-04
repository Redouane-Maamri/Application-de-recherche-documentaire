"""DocuMind AI launcher: prepare everything on first run, then open the app.

Started by the double-click files (DocuMind.command on macOS, DocuMind.bat on
Windows, documind.sh on Linux) or directly with ``python launcher.py``.
Uses the standard library only, because it runs before the dependencies are
installed.

Steps (each one is skipped when already done):
  1. check Python >= 3.11;
  2. create the virtual environment .venv and install requirements.txt;
  3. start Ollama if it is installed but not running;
  4. download the two models (chat + embeddings) if they are missing;
  5. train the document classifier if no trained model exists;
  6. start the Streamlit app and open it in the browser.

Options:
  --check       run steps 1-5 only, do not start the app
  --no-browser  do not open the browser
  --port N      first port to try (default 8501)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import venv
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV_DIR = ROOT / ".venv"
REQUIREMENTS = ROOT / "requirements.txt"
REQUIREMENTS_STAMP = VENV_DIR / ".documind-requirements.sha256"
CLASSIFIER_FILE = ROOT / "models" / "document_classifier.joblib"
MIN_PYTHON = (3, 11)

PYTHON_URL = "https://www.python.org/downloads/"
OLLAMA_URL = "https://ollama.com/download"


class LauncherError(Exception):
    """A problem the user can fix; the message says how."""

    def __init__(self, message: str, url: str | None = None):
        super().__init__(message)
        self.url = url


# -- small helpers (kept pure where possible, see tests/test_launcher.py) -------------

def step(text: str) -> None:
    print(f"\n==> {text}", flush=True)


def python_is_supported(version: tuple[int, ...] = tuple(sys.version_info[:2])) -> bool:
    return tuple(version[:2]) >= MIN_PYTHON


def venv_python(venv_dir: Path = VENV_DIR, system: str = platform.system()) -> Path:
    if system == "Windows":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def requirements_up_to_date(requirements: Path = REQUIREMENTS, stamp: Path = REQUIREMENTS_STAMP) -> bool:
    return stamp.exists() and stamp.read_text().strip() == file_sha256(requirements)


def ollama_base_url() -> str:
    host = os.environ.get("OLLAMA_HOST", "").strip() or "127.0.0.1:11434"
    if not host.startswith(("http://", "https://")):
        host = "http://" + host
    host = host.replace("://0.0.0.0", "://127.0.0.1")
    if host.count(":") == 1:  # no port given
        host += ":11434"
    return host.rstrip("/")


def model_installed(name: str, installed: set[str]) -> bool:
    return (name if ":" in name else f"{name}:latest") in installed


def required_models() -> list[str]:
    # Same defaults and environment variables as src/documind/config.py.
    return [
        os.environ.get("DOCUMIND_CHAT_MODEL", "qwen2.5:3b"),
        os.environ.get("DOCUMIND_EMBED_MODEL", "nomic-embed-text"),
    ]


def find_free_port(start: int = 8501, attempts: int = 20) -> int:
    for port in range(start, start + attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise LauncherError(f"No free port between {start} and {start + attempts - 1}.")


def run(cmd: list[str], **kwargs) -> None:
    result = subprocess.run(cmd, cwd=ROOT, **kwargs)
    if result.returncode != 0:
        raise LauncherError(f"Command failed ({result.returncode}): {' '.join(cmd)}")


def http_json(url: str, payload: dict | None = None, timeout: float = 5.0) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode() or "{}")


# -- steps ----------------------------------------------------------------------------

def check_python() -> None:
    step(f"Python {platform.python_version()}")
    if not python_is_supported():
        raise LauncherError(
            f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or newer is required "
            f"(found {platform.python_version()}). Install it, then start DocuMind again.",
            PYTHON_URL)


def ensure_environment() -> Path:
    python = venv_python()
    if not python.exists():
        step("First run: creating the Python environment (.venv)")
        venv.EnvBuilder(with_pip=True, clear=VENV_DIR.exists()).create(VENV_DIR)
    if requirements_up_to_date():
        step("Python packages already installed")
        return python
    step("Installing the Python packages (first run only, a few minutes)")
    run([str(python), "-m", "pip", "install", "--disable-pip-version-check", "--upgrade", "pip"])
    run([str(python), "-m", "pip", "install", "--disable-pip-version-check", "-r", str(REQUIREMENTS)])
    REQUIREMENTS_STAMP.write_text(file_sha256(REQUIREMENTS))
    return python


def ollama_running(base: str) -> bool:
    try:
        http_json(f"{base}/api/tags", timeout=2)
        return True
    except (urllib.error.URLError, OSError, ValueError):
        return False


def find_ollama() -> str | None:
    found = shutil.which("ollama")
    if found:
        return found
    candidates = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe",
        Path("/Applications/Ollama.app/Contents/Resources/ollama"),
        Path("/usr/local/bin/ollama"),
        Path("/opt/homebrew/bin/ollama"),
    ]
    return next((str(p) for p in candidates if p.is_file()), None)


def ensure_ollama() -> subprocess.Popen | None:
    """Return the Ollama process if this launcher started it (to stop it on exit)."""
    base = ollama_base_url()
    step(f"Ollama ({base})")
    if ollama_running(base):
        print("    already running")
        return None

    process = None
    if platform.system() == "Darwin" and Path("/Applications/Ollama.app").exists():
        subprocess.run(["open", "-g", "-a", "Ollama"], check=False)
    else:
        binary = find_ollama()
        if binary is None:
            raise LauncherError(
                "Ollama is not installed. It runs the AI models on this computer. "
                "Install it, then start DocuMind again.", OLLAMA_URL)
        flags = subprocess.CREATE_NO_WINDOW if platform.system() == "Windows" else 0  # type: ignore[attr-defined]
        process = subprocess.Popen([binary, "serve"], stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, creationflags=flags)

    print("    starting...", end="", flush=True)
    for _ in range(60):
        if ollama_running(base):
            print(" ready")
            return process
        print(".", end="", flush=True)
        time.sleep(1)
    raise LauncherError("Ollama did not start. Open the Ollama application, then start DocuMind again.")


def pull_model(base: str, name: str) -> None:
    request = urllib.request.Request(
        f"{base}/api/pull", data=json.dumps({"model": name, "stream": True}).encode(),
        headers={"Content-Type": "application/json"})
    last = ""
    with urllib.request.urlopen(request, timeout=3600) as response:
        for raw in response:
            event = json.loads(raw.decode() or "{}")
            if "error" in event:
                raise LauncherError(f"Download of {name} failed: {event['error']}")
            status = event.get("status", "")
            if event.get("total"):
                status += f" {100 * event.get('completed', 0) // event['total']}%"
            if status != last:
                print(f"\r    {name}: {status:<60}", end="", flush=True)
                last = status
    print()


def ensure_models() -> None:
    base = ollama_base_url()
    installed = {m["name"] for m in http_json(f"{base}/api/tags").get("models", [])}
    for name in required_models():
        if model_installed(name, installed):
            step(f"Model {name} already downloaded")
        else:
            step(f"Downloading the model {name} (first run only, may take several minutes)")
            pull_model(base, name)


def ensure_classifier(python: Path) -> None:
    if CLASSIFIER_FILE.exists():
        step("Document classifier already trained")
        return
    step("Training the document classifier (first run only, about one minute)")
    run([str(python), "-m", "src.classifier.preprocessing"])
    run([str(python), "-m", "src.classifier.train"])


def wait_for_app(port: int, timeout: int = 90) -> bool:
    for _ in range(timeout):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/_stcore/health", timeout=2):
                return True
        except (urllib.error.URLError, OSError):
            time.sleep(1)
    return False


def start_app(python: Path, port: int, open_browser: bool) -> int:
    url = f"http://localhost:{port}"
    step(f"Starting DocuMind on {url}")
    app = subprocess.Popen([
        str(python), "-m", "streamlit", "run", "app.py",
        # Bound to this computer only: documents must not be reachable from the network.
        f"--server.port={port}", "--server.address=localhost",
        "--server.headless=true", "--server.maxUploadSize=25",
        "--browser.gatherUsageStats=false",
    ], cwd=ROOT)
    if wait_for_app(port):
        print(f"\n    DocuMind is ready: {url}")
        print("    Keep this window open while you use the app. Press Ctrl+C here to stop it.\n")
        if open_browser:
            webbrowser.open(url)
    try:
        return app.wait()
    except KeyboardInterrupt:
        app.terminate()
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prepare and start DocuMind AI.")
    parser.add_argument("--check", action="store_true", help="prepare everything, do not start the app")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    parser.add_argument("--port", type=int, default=8501, help="first port to try")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)  # show progress immediately

    print("DocuMind AI - local document assistant")
    ollama_process = None
    try:
        check_python()
        python = ensure_environment()
        ollama_process = ensure_ollama()
        ensure_models()
        ensure_classifier(python)
        if args.check:
            step("Everything is ready. Start DocuMind without --check to open the app.")
            return 0
        return start_app(python, find_free_port(args.port), open_browser=not args.no_browser)
    except LauncherError as error:
        print(f"\n[!] {error}")
        if error.url:
            print(f"    Download page: {error.url}")
            webbrowser.open(error.url)
        return 1
    except KeyboardInterrupt:
        return 0
    finally:
        if ollama_process is not None:
            ollama_process.terminate()


if __name__ == "__main__":
    raise SystemExit(main())
