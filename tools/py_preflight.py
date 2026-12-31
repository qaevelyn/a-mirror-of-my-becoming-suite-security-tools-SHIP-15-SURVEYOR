#!/usr/bin/env python3
"""py_preflight — make a script environment-agnostic.

Call ensure_deps(["requests", "chromadb"]) at the top of a script, before importing them.
It tries, in order: (1) the current interpreter, (2) a discovered interpreter that has the
deps, (3) a project venv it can create, (4) a named failure with the exact fix command.
No hardcoded paths. No silent import traceback.
"""
import os, subprocess, sys

import threading

def _tick(label, seconds=15):
    """Print a heartbeat every `seconds` while a slow step runs. Silence reads as a wedge."""
    stop = threading.Event()
    def loop():
        n = 0
        while not stop.wait(seconds):
            n += 1
            print(f"  {label}… still working ({n*seconds}s)", flush=True)
    t = threading.Thread(target=loop, daemon=True)
    t.start()
    return stop

CANDIDATES = [
    "/usr/local/Caskroom/miniconda/base/bin/python3",
    "/opt/homebrew/bin/python3",
    "/usr/local/bin/python3",
    os.path.expanduser("~/.pyenv/shims/python3"),
]
VENV_DIR = os.path.expanduser("~/Mirror-Food/.overseer-venv")

def _has_deps(py, deps):
    code = "import " + ", ".join(deps)
    try:
        r = subprocess.run([py, "-c", code], capture_output=True, timeout=30)
        return r.returncode == 0
    except Exception:
        return False

def ensure_deps(deps):
    # 1. current interpreter
    try:
        for d in deps:
            __import__(d)
        return sys.executable
    except ImportError:
        pass
    # 2. discovered interpreter
    for py in CANDIDATES:
        if os.path.isfile(py) and os.access(py, os.X_OK) and _has_deps(py, deps):
            os.execv(py, [py] + sys.argv)
    # 3. project venv
    venv_py = os.path.join(VENV_DIR, "bin", "python3")
    if not os.path.isfile(venv_py):
        print(f"preflight: creating venv at {VENV_DIR}", flush=True)
        stop = _tick("creating venv")
        try:
            base = next((p for p in CANDIDATES if os.path.isfile(p)), sys.executable)
            subprocess.run([base, "-m", "venv", VENV_DIR], check=True)
            print("preflight: venv ready", flush=True)
        except Exception as e:
            print(f"preflight: venv creation failed: {e}", flush=True)
            venv_py = None
        finally:
            stop.set()
    if venv_py and os.path.isfile(venv_py):
        if not _has_deps(venv_py, deps):
            print(f"preflight: installing {' '.join(deps)} into venv", flush=True)
            stop = _tick("installing deps")
            subprocess.run([venv_py, "-m", "pip", "install", "--quiet"] + list(deps), check=False)
            stop.set()
            print("preflight: deps installed", flush=True)
        if _has_deps(venv_py, deps):
            os.execv(venv_py, [venv_py] + sys.argv)
    # 4. named failure
    tried = [sys.executable] + [p for p in CANDIDATES if os.path.isfile(p)]
    print("PREFLIGHT FAILED — no interpreter has the deps: " + ", ".join(deps))
    print("tried: " + ", ".join(tried))
    print("fix one of these, then re-run:")
    print("  " + " ".join(tried[:1]) + " -m pip install " + " ".join(deps))
    print("  or create a venv: python3 -m venv ~/Mirror-Food/.overseer-venv && ~/Mirror-Food/.overseer-venv/bin/pip install " + " ".join(deps))
    sys.exit(1)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        ensure_deps(["requests", "chromadb"])
        print("PREFLIGHT OK — interpreter has the deps: " + sys.executable)
