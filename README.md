# CodeForge 🔨

> **Intelligent Code Analysis, Machine Learning Vulnerability Risk Scoring, AI Auto-Fixes & Competitive Programming Arena**

CodeForge is a developer-focused code analyzer and repair tool for Python files. It combines deterministic static analysis (**Ruff** + **Bandit**), an Abstract Syntax Tree (AST) machine-learning vulnerability risk-score model (**Scikit-Learn**), and **Google Gemini AI** to analyze code, explain issues, generate targeted fixes, and honestly validate them before they are marked safe. It also features a multi-language **Competitive Programming Compiler & Judge** with empirical execution metrics and asymptotic Big-O complexity analysis.

---

## 📚 Essential Project Documentation

In accordance with our engineering standards, complete project documentation is maintained in the [`docs/`](file:///c:/Users/thear/OneDrive/Desktop/minor/docs/) directory:

| No. | Document | Description | Link |
|---|---|---|---|
| 1 | **ARCHITECTURE.md** | Complete technical architecture, component design, data flow, ER models, and API endpoints. | [Read ARCHITECTURE.md](file:///c:/Users/thear/OneDrive/Desktop/minor/docs/ARCHITECTURE.md) |
| 2 | **DESIGN.md** | UI/UX guidelines, color palette tokens (Dark & Light), typography, Monaco editor styling, and components. | [Read DESIGN.md](file:///c:/Users/thear/OneDrive/Desktop/minor/docs/DESIGN.md) |
| 3 | **README.md** | Primary project overview, quick start, installation, feature guide, and usage instructions. | [Read README.md](file:///c:/Users/thear/OneDrive/Desktop/minor/README.md) |
| 4 | **REQUIREMENTS.md** | Functional & non-functional requirements, user personas, validation rules, and limitations. | [Read REQUIREMENTS.md](file:///c:/Users/thear/OneDrive/Desktop/minor/docs/REQUIREMENTS.md) |
| 5 | **DEVELOPMENT.md** | Development standards, coding conventions, Git workflow, testing procedures, and troubleshooting. | [Read DEVELOPMENT.md](file:///c:/Users/thear/OneDrive/Desktop/minor/docs/DEVELOPMENT.md) |

---

## ⚡ Quick Start (One-Click Setup & Launch)

You can launch the entire project (backend, database, dependencies, and frontend) with a single command or double-click:

- **Windows (Double-Click or Command Prompt)**:
  ```cmd
  start.bat
  ```
- **Cross-Platform (Python)**:
  ```bash
  python start.py
  ```
- **Linux / macOS / WSL**:
  ```bash
  chmod +x start.sh
  ./start.sh
  ```

This will automatically:
1. Verify and install any missing Python backend requirements (`requirements.txt`).
2. Initialize `.env` configuration from `.env.example`.
3. Apply Django database migrations (`manage.py migrate`).
4. Verify and install frontend `npm` dependencies.
5. Launch the Django API backend (`http://localhost:8000`).
6. Launch the Vite frontend (`http://localhost:5173`).
7. Open the application in your default web browser.

---

## 🚀 Key Features

- **Multi-Layer Analysis Pipeline**:
  - **Static Analysis (Ruff & Bandit)**: Detects syntax errors, code smells, dead imports, and security vulnerabilities.
  - **Machine Learning Risk Scoring**: AST-based function scoring using a Scikit-Learn model to predict vulnerability risk in functions.
  - **AI Explanations & Auto-Fixes (Gemini)**: Generates clear, non-jargon explanations of *what* is wrong, *why* it matters, and *how* to fix it.
  - **Honest Automated Validation**: Fixes are re-scanned using `compile()`, Ruff, and Bandit. A fix is marked `Validated` **only** if the syntax check passes, the target rule count drops, and no new issues appear.
- **Competitive Programming Compiler & Testing Arena**:
  - **Multi-Language Support**: Run Python 3, C++ (C++17), C (C11), JavaScript (Node.js), and Java.
  - **Custom Test Cases & Judge**: Add, edit, or remove multiple test cases with stdin and optional expected output. Compares actual vs expected outputs, highlights diffs, and computes verdicts (`Accepted`, `Wrong Answer`, `Time Limit Exceeded`, `Runtime Error`, `Compilation Error`).
  - **Empirical Execution Metrics**: Measures real wall-clock execution time (ms) and peak memory consumption (MB).
  - **Asymptotic Time & Space Complexity Engine**: Analyzes Big-O Time Complexity ($O(1)$, $O(\log N)$, $O(N)$, $O(N \log N)$, $O(N^2)$, $O(2^N)$) and Space Complexity ($O(1)$, $O(N)$, $O(N^2)$), provides best/worst-case breakdowns, and checks competitive programming feasibility (e.g. $N \le 10^5$ constraints under 1.0s limit).
  - **Classic CP Problem Presets**: Built-in templates for Two Sum, Maximum Subarray (Kadane's), and Valid Parentheses.
- **Developer Experience**:
  - Interactive Monaco Code Editor with error markers and line-highlighting.
  - Interactive unified diff viewer (`+` additions, `-` deletions).
  - Single-click **Apply Fix**, **Reject**, or **Ignore**, persisted directly to the database.
  - Support for `.py` file drag-and-drop upload (up to 250 KB) and direct code pasting.
  - Multi-key Gemini AI failover (`GEMINI_API_KEYS`) with rate-limit cooldown.
  - Email/username registration & login with per-user scan isolation and 1-Click Demo access.
  - Dark and Light themes with seamless toggling.
