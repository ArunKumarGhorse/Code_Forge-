#!/usr/bin/env python3
"""
CodeForge All-in-One Setup & Startup Launcher
Automatically sets up all dependencies (backend & frontend), configures environment,
runs database migrations, starts both servers, and opens the application in your browser.
"""

import os
import sys
import time
import shutil
import signal
import threading
import subprocess
import webbrowser
from pathlib import Path

# ANSI colors for readable logging
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BOLD = "\033[1m"
RESET = "\033[0m"

# Enable VT100 colors on Windows console if supported
if sys.platform == "win32":
    os.system("")

def log(msg: str, color: str = CYAN):
    print(f"{color}{BOLD}[CodeForge]{RESET} {msg}", flush=True)

def find_project_directories():
    """Locates codeforge-backend and frontend whether run from minor/ or Code_Forge--arun/."""
    script_dir = Path(__file__).resolve().parent

    candidates = [
        script_dir,
        script_dir / "Code_Forge--arun",
        script_dir.parent / "Code_Forge--arun",
    ]

    for candidate in candidates:
        backend = candidate / "codeforge-backend"
        frontend = candidate / "frontend"
        if backend.is_dir() and frontend.is_dir():
            return backend, frontend

    # Fallback search
    for path in script_dir.rglob("codeforge-backend"):
        if path.is_dir() and (path.parent / "frontend").is_dir():
            return path, path.parent / "frontend"

    log("Error: Could not locate 'codeforge-backend' and 'frontend' directories.", RED)
    sys.exit(1)

def ensure_env_file(backend_dir: Path):
    """Copies .env.example to .env if .env does not exist."""
    env_file = backend_dir / ".env"
    env_example = backend_dir / ".env.example"

    if not env_file.exists():
        if env_example.exists():
            shutil.copyfile(env_example, env_file)
            log("Created .env file from .env.example", GREEN)
            log("Note: You can add your GEMINI_API_KEY in codeforge-backend/.env for AI features.", YELLOW)
        else:
            with open(env_file, "w", encoding="utf-8") as f:
                f.write("GEMINI_API_KEY=\n")
            log("Created empty .env file in backend directory.", YELLOW)
    else:
        log("Backend .env file found.", GREEN)

def setup_backend(backend_dir: Path, python_exe: str):
    """Installs backend requirements and runs database migrations."""
    log("Checking & installing Python backend dependencies...", CYAN)
    req_file = backend_dir / "requirements.txt"
    if req_file.exists():
        install_cmd = [python_exe, "-m", "pip", "install", "-r", str(req_file)]
        res = subprocess.run(install_cmd, cwd=backend_dir)
        if res.returncode != 0:
            log("Warning: pip install finished with warnings/errors. Continuing startup...", YELLOW)
        else:
            log("Backend dependencies up to date.", GREEN)

    log("Running Django database migrations...", CYAN)
    migrate_cmd = [python_exe, "manage.py", "migrate"]
    res = subprocess.run(migrate_cmd, cwd=backend_dir)
    if res.returncode != 0:
        log("Error: manage.py migrate failed.", RED)
        sys.exit(1)
    log("Database migrations applied successfully.", GREEN)

def setup_frontend(frontend_dir: Path):
    """Ensures Node.js is installed and installs frontend npm packages."""
    node_exe = shutil.which("node")
    if not node_exe:
        log("Error: Node.js was not found in PATH! Please install Node.js from https://nodejs.org/", RED)
        sys.exit(1)

    # On Windows, npm.cmd avoids PowerShell script execution policy blocks
    npm_exe = shutil.which("npm.cmd") if sys.platform == "win32" else shutil.which("npm")
    if not npm_exe:
        npm_exe = "npm"

    node_modules = frontend_dir / "node_modules"
    if not node_modules.exists() or not any(node_modules.iterdir()):
        log("Installing frontend dependencies (npm install)...", CYAN)
        res = subprocess.run([npm_exe, "install"], cwd=frontend_dir, shell=(sys.platform == "win32"))
        if res.returncode != 0:
            log("Error: npm install failed.", RED)
            sys.exit(1)
        log("Frontend dependencies installed.", GREEN)
    else:
        log("Frontend dependencies already installed.", GREEN)

    return npm_exe

def stream_logs(process, prefix: str, color: str):
    """Streams process stdout/stderr with a colored prefix."""
    try:
        for line in iter(process.stdout.readline, ""):
            if not line:
                break
            line_str = line.rstrip()
            if line_str:
                print(f"{color}{BOLD}[{prefix}]{RESET} {line_str}", flush=True)
    except Exception:
        pass

def main():
    print(f"""
{CYAN}{BOLD}=============================================================
             CodeForge - Auto-Setup & Start                
============================================================={RESET}
""")

    backend_dir, frontend_dir = find_project_directories()
    
    # Use current running python if django is available, else try venv or fallback
    try:
        import django  # noqa: F401
        python_exe = sys.executable
    except ImportError:
        venv_python = backend_dir / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        if venv_python.exists():
            python_exe = str(venv_python)
        else:
            python_exe = sys.executable

    log(f"Backend Directory:  {backend_dir}", CYAN)
    log(f"Frontend Directory: {frontend_dir}", CYAN)
    log(f"Python Executable:  {python_exe}", CYAN)
    print()

    # Step 1: Ensure .env exists
    ensure_env_file(backend_dir)

    # Step 2: Backend setup (pip & migrations)
    setup_backend(backend_dir, python_exe)

    # Step 3: Frontend setup (npm install)
    npm_exe = setup_frontend(frontend_dir)

    print()
    log("All requirements checked and configured!", GREEN)
    log("Starting Backend (Django) on http://localhost:8000 ...", CYAN)
    log("Starting Frontend (Vite) on http://localhost:5173 ...", CYAN)
    log("Press Ctrl+C at any time to safely stop both servers.\n", YELLOW)

    # Launch Django Backend
    backend_proc = subprocess.Popen(
        [python_exe, "manage.py", "runserver", "127.0.0.1:8000"],
        cwd=backend_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    # Launch Vite Frontend
    frontend_proc = subprocess.Popen(
        [npm_exe, "run", "dev"],
        cwd=frontend_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        shell=(sys.platform == "win32")
    )

    # Start log streaming threads
    t_back = threading.Thread(target=stream_logs, args=(backend_proc, "Backend", CYAN), daemon=True)
    t_front = threading.Thread(target=stream_logs, args=(frontend_proc, "Frontend", GREEN), daemon=True)
    t_back.start()
    t_front.start()

    # Open browser once ready
    def open_browser():
        time.sleep(2.5)
        log("Opening CodeForge in your default web browser...", GREEN)
        webbrowser.open("http://localhost:5173")

    threading.Thread(target=open_browser, daemon=True).start()

    # Wait for either process or handle Ctrl+C
    def cleanup(signum=None, frame=None):
        log("\nStopping servers...", YELLOW)
        try:
            if backend_proc.poll() is None:
                backend_proc.terminate()
        except Exception:
            pass
        try:
            if frontend_proc.poll() is None:
                if sys.platform == "win32":
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(frontend_proc.pid)], capture_output=True)
                else:
                    frontend_proc.terminate()
        except Exception:
            pass
        log("CodeForge servers stopped. Goodbye!", GREEN)
        sys.exit(0)

    signal.signal(signal.SIGINT, cleanup)
    signal.signal(signal.SIGTERM, cleanup)

    try:
        while True:
            b_code = backend_proc.poll()
            f_code = frontend_proc.poll()
            if b_code is not None:
                log(f"Backend server stopped (exit code {b_code}). Exiting.", RED)
                cleanup()
                break
            if f_code is not None:
                log(f"Frontend server stopped (exit code {f_code}). Exiting.", RED)
                cleanup()
                break
            time.sleep(0.5)
    except KeyboardInterrupt:
        cleanup()

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log(f"Unexpected error: {e}", RED)
        if sys.platform == "win32":
            input("\nPress Enter to exit...")
        sys.exit(1)
