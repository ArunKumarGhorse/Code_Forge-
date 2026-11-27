# CodeForge Architecture Documentation

This document outlines the technical architecture, component design, data flow, API design, and security model of **CodeForge** — an intelligent, developer-focused code analyzer, repair engine, and competitive programming compiler.

---

## 1. High-Level System Architecture

CodeForge uses a decoupled client-server architecture consisting of a **React + Vite** single-page application (SPA) on the frontend and a **Django + Django REST Framework (DRF)** application on the backend, with an embedded **Scikit-Learn** machine learning model, deterministic static analysis engines (**Ruff** and **Bandit**), and integration with **Google Gemini AI**.

```mermaid
graph TD
    User([Developer / User]) <-->|Browser UI / Monaco Editor| Frontend[React 18 + Vite SPA]
    Frontend <-->|REST API JSON /api/| Backend[Django 4.2 + DRF Backend]
    
    subgraph Backend Core
        Backend --> Views[API Views & Controllers]
        Views --> DB[(SQLite Database)]
        Views --> Runner[Analysis Runner Pipeline]
        Views --> CompilerEngine[Compiler & CP Judge Engine]
        Views --> AIProvider[Gemini AI Provider]
        
        Runner --> Ruff[Ruff Static Analyzer]
        Runner --> Bandit[Bandit Security Scanner]
        Runner --> ML[Scikit-Learn AST Model]
        
        AIProvider --> GeminiAPI[Google Gemini API]
        
        CompilerEngine --> SubprocessRunner[Sandboxed Subprocess Execution]
        SubprocessRunner --> Runtimes[Python / Node.js / GCC / Clang / Java]
    end
```

---

## 2. Directory & Repository Structure

```text
minor/
├── docs/
│   ├── ARCHITECTURE.md       # Complete technical architecture & system design
│   ├── DESIGN.md             # UI/UX design system, color palette & typography
│   ├── REQUIREMENTS.md       # Functional & non-functional requirements
│   └── DEVELOPMENT.md        # Coding standards, workflows & contribution guide
├── README.md                 # Primary project overview and quick start guide
├── start.bat                 # One-click Windows project launcher
├── start.py                  # Cross-platform startup orchestrator
├── start.sh                  # Bash / Linux / macOS startup script
└── Code_Forge--arun/
    ├── start.bat
    ├── start.py
    ├── start.sh
    ├── docs/                 # Mirrored project documentation
    ├── codeforge-backend/
    │   ├── manage.py
    │   ├── requirements.txt  # Python backend dependencies
    │   ├── .env.example      # Template for environment secrets
    │   ├── config/
    │   │   ├── settings.py   # Django settings, middleware, database config
    │   │   ├── urls.py       # Global URL router (/api/)
    │   │   ├── wsgi.py
    │   │   └── asgi.py
    │   └── analysis/
    │       ├── models.py     # Database entities (Analysis, Issue, UserProfile, LoginRecord)
    │       ├── views.py      # REST API viewsets & action handlers
    │       ├── urls.py       # API routing under /api/
    │       ├── serializers.py# DRF ModelSerializers
    │       ├── runner.py     # Background orchestrator for Ruff, Bandit & ML pipeline
    │       ├── fixes.py      # AST context extractor, unified diff generator & 3-step validator
    │       ├── ml.py         # AST function feature extraction & scikit-learn inference
    │       ├── model.joblib  # Pre-trained vulnerability classification model
    │       ├── compiler.py   # Multi-language compiler, testcase judge & Big-O complexity engine
    │       ├── ai.py         # Gemini API client with prompt injection guard
    │       └── tests.py      # Comprehensive automated unit & integration test suite
    └── frontend/
        ├── index.html        # HTML5 entrypoint with Google Fonts
        ├── package.json      # NPM dependencies & scripts
        ├── vite.config.js    # Vite config with /api reverse proxy to :8000
        └── src/
            ├── main.jsx      # React root rendering
            ├── App.jsx       # Theme provider, tab router & layout shell
            ├── index.css     # CSS variable design system (Dark & Light tokens)
            ├── LandingPage.jsx # Hero showcase and product intro
            ├── NewAnalysis.jsx # Code paste & .py file drag-and-drop scanner
            ├── Results.jsx   # Split view: Monaco editor, issue list, diff viewer & fix controls
            ├── Compiler.jsx  # CP arena: editor, multi-language runner, judge & Big-O analyzer
            ├── Dashboard.jsx # Metrics, tool breakdown, severity distribution
            ├── History.jsx   # Historical scan viewer & past run reloader
            ├── Auth.jsx      # User authentication & registration UI (email/username + demo)
            └── data.js       # Starter code snippets and CP problem templates
```

---

## 3. Core Subsystems & Components

### 3.1 Static & Deterministic Analysis Engine
- **Ruff**: High-performance Python linter detecting syntax errors, code smells, dead imports, undefined variables, and idiomatic violations.
- **Bandit**: Security-oriented static analyzer detecting vulnerability patterns (e.g., hardcoded passwords, unsafe deserialization, SQL injection, shell command execution).
- **Execution Model**: Uploaded or pasted code is written to an isolated temporary file on disk (`tempfile.NamedTemporaryFile`). Static analyzers run via `subprocess.run` with strict timeouts (5 seconds).

### 3.2 Machine Learning Risk Scoring Engine
- **Location**: `analysis/ml.py` and `analysis/model.joblib`.
- **Methodology**: Parses input code into an Abstract Syntax Tree (AST), traverses function definitions (`ast.FunctionDef`), and extracts syntactic features (cyclomatic complexity, AST depth, call frequency, exception handlers).
- **Model Pipeline**: TF-IDF Vectorizer + Scikit-Learn Logistic Regression / Classifier trained on historical vulnerability datasets.
- **Confidence Output**: Predicts a probability score ($0.0 \dots 1.0$). If score $\ge 0.5$, an issue is flagged as `ML model (unverified)`.

### 3.3 AI Explanation & Targeted Auto-Fix Engine
- **Provider**: Google Gemini API via `analysis/ai.py` (`GeminiProvider`) with multi-key round-robin rotation (`GEMINI_API_KEYS`), automatic rate-limit cooldown, and model failover (`gemini-2.5-flash-lite`, `gemini-flash-latest`, `gemini-2.5-flash`, `gemini-3-flash-preview`, `gemini-pro-latest`).
- **Prompt Injection Defense**:
  - Code submitted to Gemini is enclosed in unambiguous boundary tags:
    ```
    <<<CODE_SNIPPET_START>>>
    [User Code]
    <<<CODE_SNIPPET_END>>>
    ```
  - System instructions strictly prohibit the LLM from executing or following any instructions contained within comments or strings in the user snippet.
- **Structure**: Generates structured explanations:
  - **What**: Concise explanation of the flaw.
  - **Why**: Security impact or performance implication.
  - **How**: Step-by-step remediation guide.
  - **Fix Snippet**: Direct replacement code for the targeted AST node.

### 3.4 Honest Automated Fix Validation Pipeline
CodeForge does not trust generated fixes blindly. In `analysis/fixes.py`, a 3-step validation pipeline determines whether a fix is truly safe:

```mermaid
flowchart TD
    FixGen[Gemini Generates Targeted Fix] --> Splice[AST Splicing: Inject fix into original code]
    Splice --> Step1{Step 1: compile check}
    Step1 -- Fails --> Inval1[Mark: Validation Failed - Syntax Error]
    Step1 -- Passes --> Step2{Step 2: Ruff Rescan}
    Step2 -- Target rule still present --> Inval2[Mark: Validation Failed - Issue Unresolved]
    Step2 -- Target rule eliminated --> Step3{Step 3: Bandit Rescan}
    Step3 -- New vulnerabilities created --> Inval3[Mark: Validation Failed - Introduced New Issue]
    Step3 -- Clean rescan --> Validated[Mark: Validated Safe]
```

- **Validation States**:
  - `Validated`: All checks passed; rule count decreased; no new errors.
  - `Validation incomplete`: Applied to ML predictions where deterministic rules cannot verify statistical findings.
  - `Validation failed`: Syntax failed or new issues emerged.

### 3.5 Competitive Programming Compiler & Testcase Judge
- **Location**: `analysis/compiler.py` and `frontend/src/Compiler.jsx`.
- **Supported Languages**: Python 3, C++ (C++17), C (C11), JavaScript (Node.js), Java.
- **Execution Lifecycle**:
  1. Writes source to a clean temporary directory.
  2. Compiles if necessary (`g++`, `gcc`, `javac`) capturing compilation errors.
  3. Executes the binary with custom stdin inputs under strict timeouts (3.0s default).
  4. Empirical measurements: Wall-clock execution time (`time.perf_counter`) in milliseconds and peak memory consumption (`resource.ru_maxrss` / platform-safe memory measurement).
  5. Testcase Judge: Compares actual vs expected outputs, highlighting unified diffs, assigning verdicts: `Accepted`, `Wrong Answer`, `Time Limit Exceeded`, `Runtime Error`, `Compilation Error`.
- **Asymptotic Complexity Engine**:
  - Combines static AST analysis (nested loops, recursion, branching) with Gemini AI heuristic analysis to calculate Big-O Time ($O(1), O(\log N), O(N), O(N \log N), O(N^2), O(2^N)$) and Space complexities ($O(1), O(N), O(N^2)$).
  - Evaluates competitive programming feasibility for common constraints (e.g. $N \le 10^5$ operations in 1.0 second).

---

## 4. Database Schema & Data Models

```mermaid
erDiagram
    User ||--o| UserProfile : "has profile"
    User ||--o{ LoginRecord : "has logs"
    User ||--o{ Analysis : "submits"
    Analysis ||--o{ Issue : "contains"

    UserProfile {
        int id PK
        int user_id FK
        string role
        string tier
        string avatar
        datetime created_at
        datetime last_login_at
    }

    LoginRecord {
        int id PK
        int user_id FK
        string identifier
        string action
        string status
        string ip_address
        string user_agent
        datetime timestamp
    }

    Analysis {
        int id PK
        int user_id FK
        string filename
        text code
        string status
        int stage
        datetime created
    }

    Issue {
        int id PK
        int analysis_id FK
        string title
        string severity
        float confidence
        int line
        string rule
        string source
        text what
        text why
        text how
        text fix_diff
        string validation
        text fixed_code
        string status
    }
```

---

## 5. API Design & Endpoints

| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `POST` | `/api/analyses/` | Upload `.py` file or raw code string to initiate scan | Optional (Guest or User) |
| `GET` | `/api/analyses/<id>/` | Fetch status and code for an analysis | No |
| `GET` | `/api/analyses/<id>/issues/` | Retrieve detected issues for an analysis | No |
| `DELETE` | `/api/analyses/clear/` | Purge past analysis records | Optional |
| `POST` | `/api/issues/<id>/generate-fix/` | Request Gemini AI fix and trigger honest validation | No |
| `POST` | `/api/issues/<id>/status/` | Update issue state (`applied`, `rejected`, `ignored`) | No |
| `GET` | `/api/dashboard/` | Real-time severity metrics, tool breakdown, history | No |
| `POST` | `/api/compiler/run/` | Execute code with testcases & empirical metrics | No |
| `POST` | `/api/compiler/complexity/` | Evaluate Big-O Time & Space complexity | No |
| `GET` | `/api/compiler/languages/` | List supported runtimes and CP problem presets | No |
| `POST` | `/api/compiler/inspect/` | Fast inline static linting for compiler editor | No |
| `POST` | `/api/chatbot/` | Conversational code repair assistant | No |
| `POST` | `/api/auth/register/` | Register new user account | No |
| `POST` | `/api/auth/login/` | Authenticate user session | No |
| `GET` | `/api/auth/me/` | Fetch current session profile | Yes |

---

## 6. Security & Safety Principles

1. **No Code Execution During Scanning**: Analysis of uploaded/pasted Python files is **strictly static** (AST parsing, Ruff, Bandit). User-submitted code is never imported or executed in the backend environment.
2. **Compiler Sandbox Isolation**: Code submitted to the Competitive Programming arena runs in ephemeral subdirectories with strict execution time limits (default 3.0 seconds) and output buffer truncation (50 KB stdout, 20 KB stderr) to prevent denial-of-service.
3. **Cross-Site Scripting (XSS) Mitigation**: Code snippets and diffs rendered in Monaco Editor and React components are treated strictly as string data, never evaluated as raw HTML.
4. **Prompt Injection Hardening**: All LLM interactions wrap user input inside strict delimiters (`<<<CODE_SNIPPET_START>>>`) and enforce role separation in prompt templates.
