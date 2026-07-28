# Installation Guide — AI Workspace Development Environment

This guide walks through installing and verifying every tool required for
Track 2 (NLP & AI Agents) — Week 1. Follow it top to bottom, in order.

---

## 1. Python 3.11+

### Windows
1. Go to https://www.python.org/downloads/
2. Download the latest **Python 3.11+** installer (3.12/3.13 also work).
3. Run the installer — **check the box "Add python.exe to PATH"** before clicking Install. This step is the #1 cause of "python is not recognized" errors if skipped.
4. Click **Install Now**.

### macOS
```bash
brew install python@3.11
```
(If you don't have Homebrew: install it first from https://brew.sh)

### Linux (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install python3.11 python3.11-venv python3-pip
```

### ✅ Verify
```bash
python --version
# or on macOS/Linux if `python` maps to Python 2:
python3 --version
```
Expected output: `Python 3.11.x` or higher.

Also verify pip is available:
```bash
pip --version
# or
pip3 --version
```

---

## 2. VS Code

1. Download from https://code.visualstudio.com/
2. Run the installer:
   - **Windows**: during setup, check **"Add to PATH"** and **"Add 'Open with Code' action"**.
   - **macOS**: drag `Visual Studio Code.app` into `Applications`, then open it once.
   - **Linux**: install the `.deb`/`.rpm` package, or use:
     ```bash
     sudo snap install code --classic
     ```
3. Install the **Python extension** (by Microsoft) from the Extensions panel (`Ctrl+Shift+X` / `Cmd+Shift+X`) — search "Python" and click Install.

### ✅ Verify
```bash
code --version
```
Expected output: a version number (e.g. `1.9x.x`) followed by a commit hash and architecture. If this fails, restart your terminal after installation — PATH changes need a fresh shell session.

---

## 3. Cursor AI

1. Download from https://www.cursor.com/
2. Install it the same way as VS Code for your OS (Cursor is built on the same editor shell, so the installer flow is nearly identical).
3. On first launch, sign in and optionally import your VS Code settings/extensions when prompted.

### ✅ Verify
- Open Cursor and confirm the editor launches without errors.
- Open the AI chat panel (default shortcut `Ctrl+L` / `Cmd+L`) and send a test message to confirm the AI features are active.
- If you installed the CLI shim during setup, you can also check:
  ```bash
  cursor --version
  ```

---

## 4. Git

### Windows
1. Download from https://git-scm.com/download/win
2. Run the installer — default options are fine for this fellowship. When prompted for a default editor, choose whichever you're comfortable with (VS Code is a safe choice if offered).

### macOS
```bash
brew install git
```
(Git also often comes pre-installed via Xcode Command Line Tools: `xcode-select --install`)

### Linux (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install git
```

### ✅ Verify
```bash
git --version
```
Expected output: `git version 2.x.x` or higher.

---

## 5. Python Packages

These power the AI Workspace application: `openai`, `streamlit`,
`python-dotenv`, `requests`, `pydantic`.

### Step 1 — Create a project folder and virtual environment
A virtual environment keeps this project's packages isolated from other
Python projects on your machine — always use one.

```bash
mkdir ai-workspace
cd ai-workspace

# Create the virtual environment
python -m venv venv

# Activate it
# Windows (cmd.exe):
venv\Scripts\activate
# Windows (PowerShell):
venv\Scripts\Activate.ps1
# macOS/Linux:
source venv/bin/activate
```
You'll know it worked when your terminal prompt shows `(venv)` at the start of the line.

### Step 2 — Install the packages
With the virtual environment active:
 
```bash
pip install -r requirements.txt
```
`requirements.txt` file contains:
```txt
openai
streamlit
python-dotenv
requests
pydantic
```

### ✅ Verify
Run this one-liner to confirm every package imports correctly and print its version:
```bash
python -c "import openai, streamlit, dotenv, requests, pydantic; print('openai:', openai.__version__); print('streamlit:', streamlit.__version__); print('requests:', requests.__version__); print('pydantic:', pydantic.__version__)"
```
Expected output: five import statements complete with no `ModuleNotFoundError`, followed by version numbers printed for each package.

You can also check individually:
```bash
pip show openai
pip show streamlit
pip show python-dotenv
pip show requests
pip show pydantic
```

---

## Common Issues & Fixes

| Symptom | Likely Cause | Fix |
|---|---|---|
| `'python' is not recognized` (Windows) | Python not added to PATH during install | Reinstall Python and check "Add python.exe to PATH", or manually add it in System Environment Variables |
| `pip: command not found` | Using a Python install without pip, or wrong shell PATH | Try `python -m pip --version`; reinstall Python with pip included (default on python.org installer) |
| `ModuleNotFoundError` after `pip install` | Package installed outside the active virtual environment | Confirm `(venv)` appears in your prompt before installing; reactivate with `source venv/bin/activate` (or the Windows equivalent) |
| `git: command not found` right after installing | PATH not refreshed in the current terminal session | Close and reopen your terminal, or restart VS Code/Cursor |
| Cursor/VS Code opens but Python extension doesn't detect the interpreter | Extension hasn't been pointed at the venv | In VS Code/Cursor, press `Ctrl+Shift+P` → "Python: Select Interpreter" → choose the `venv` interpreter |

---
