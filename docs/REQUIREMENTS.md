# CodeForge Requirements Specification

This document outlines the functional requirements, non-functional requirements, user personas, operational constraints, and domain rules for the **CodeForge** platform.

---

## 1. Project Objectives & Problem Statement

### 1.1 Problem Statement
Modern software developers and students frequently encounter code smells, security vulnerabilities, and algorithmic bottlenecks. Traditional linters produce obscure error codes without clear remediation steps, while generative AI coding assistants often generate unverified, hallucinated code that introduces new syntax errors or secondary vulnerabilities.

### 1.2 Mission & Goals
CodeForge solves these challenges by combining:
1. **Deterministic Static Analysis** (Ruff and Bandit) for grounded, reproducible flaw detection.
2. **Machine Learning Risk Scoring** for predicting potential architectural vulnerabilities in functions.
3. **AI Explanation & Targeted Fix Generation** (Google Gemini) that explains issues in plain English and writes targeted replacements.
4. **Honest Automated Validation** that rescans and tests fixes before declaring them safe.
5. **A Competitive Programming Arena** with multi-language execution, custom testcase judge, and asymptotic Big-O complexity analysis.

---

## 2. User Roles & Personas

| Role | Description | Core Use Cases |
|---|---|---|
| **Software Engineer / Developer** | Professional or hobbyist developer writing Python applications | Uploads `.py` code, inspects linting and security vulnerabilities, reviews unified diffs, applies validated fixes. |
| **Competitive Programmer / Student** | Individual practicing algorithmic challenges and DSA problems | Writes solutions in Python, C++, C, JavaScript, or Java, runs custom testcases against judge, verifies Big-O constraints. |
| **Security Reviewer / Lead** | Engineer auditing codebases for vulnerabilities | Inspects Bandit security findings, reviews ML risk scores, checks login and audit trails in the Dashboard. |

---

## 3. Functional Requirements

### FR-1: Code Ingestion & Analysis Management
- **FR-1.1**: The system must allow users to upload single Python (`.py`) files up to 250 KB via drag-and-drop or file picker.
- **FR-1.2**: The system must support direct code pasting into a Monaco Editor interface.
- **FR-1.3**: The system must track each analysis run with status states (`QUEUED`, `RUNNING`, `COMPLETED`, `FAILED`) and step progress.
- **FR-1.4**: Users must be able to view past scan history and reload previous analyses.

### FR-2: Multi-Layer Static & Deterministic Analysis
- **FR-2.1**: The system must run Ruff on submitted code to detect syntax errors, code smells, dead code, and PEP8 violations.
- **FR-2.2**: The system must run Bandit on submitted code to detect security vulnerabilities (e.g., hardcoded passwords, shell injections, unsafe deserialization).
- **FR-2.3**: Findings must include rule ID, title, severity (`critical`, `high`, `medium`, `low`), line number, and confidence score.

### FR-3: Machine Learning Risk Scoring
- **FR-3.1**: The system must parse code into an AST and extract function-level syntactic features.
- **FR-3.2**: The Scikit-Learn model (`model.joblib`) must infer vulnerability probabilities for functions.
- **FR-3.3**: Findings generated via ML must be explicitly labeled as *"ML model (unverified)"*.

### FR-4: AI Explanation & Auto-Fix Generation
- **FR-4.1**: For each detected issue, the system must generate plain-English explanations answering:
  - **What**: What the problem is.
  - **Why**: Why the problem impacts security, performance, or correctness.
  - **How**: How the developer should remediate the issue.
- **FR-4.2**: The system must generate targeted replacement code for the affected function or line block.
- **FR-4.3**: All prompt communications with Gemini must enforce prompt injection defense using strict boundary delimiters.

### FR-5: Honest Automated Fix Validation
- **FR-5.1**: Upon receiving an AI fix, the system must perform AST splicing to replace the target snippet in a temporary file.
- **FR-5.2**: The system must run `compile()` on the patched code. If compilation fails, the fix must be flagged `Validation failed` (Syntax Error).
- **FR-5.3**: The system must rescan the patched code with Ruff. If the target rule remains, the fix must be flagged `Validation failed`.
- **FR-5.4**: The system must rescan the patched code with Bandit. If new security issues are introduced, the fix must be flagged `Validation failed`.
- **FR-5.5**: A fix may be marked `Validated` **only** if all 3 checks pass and no new errors emerge.

### FR-6: Competitive Programming Compiler & Judge
- **FR-6.1**: The compiler must support Python 3, C++ (C++17), C (C11), JavaScript (Node.js), and Java.
- **FR-6.2**: The system must allow users to define multiple testcases with custom `stdin` inputs and optional `expected_output`.
- **FR-6.3**: The judge engine must compare actual outputs against expected outputs and assign verdicts:
  - `Accepted (AC)`
  - `Wrong Answer (WA)`
  - `Time Limit Exceeded (TLE)`
  - `Runtime Error (RE)`
  - `Compilation Error (CE)`
- **FR-6.4**: Execution must record empirical metrics: wall-clock time in milliseconds (`ms`) and peak memory usage in megabytes (`MB`).

### FR-7: Asymptotic Big-O Complexity Analysis
- **FR-7.1**: The system must evaluate Big-O Time Complexity ($O(1)$, $O(\log N)$, $O(N)$, $O(N \log N)$, $O(N^2)$, $O(2^N)$).
- **FR-7.2**: The system must evaluate Big-O Space Complexity ($O(1)$, $O(N)$, $O(N^2)$).
- **FR-7.3**: The system must compute constraint feasibility for standard CP limits (e.g., $N \le 10^5$ operations in 1.0 second).

### FR-8: User Management & Authentication
- **FR-8.1**: The platform must support guest usage without requiring mandatory login for quick scans.
- **FR-8.2**: The platform must support user registration and login with session tracking.
- **FR-8.3**: All authentication attempts must log `LoginRecord` entries (action, status, IP, timestamp) for auditability.

---

## 4. Non-Functional Requirements

### NFR-1: Performance & Latency
- Static analysis execution (Ruff + Bandit) must complete in $\le 3.0\text{s}$ for files up to 200 KB.
- The web frontend must render initial views in $< 1.5\text{s}$.
- Compiler execution timeout must be enforced at $\le 3.0\text{s}$ per testcase to avoid resource exhaustion.

### NFR-2: Security & Isolation
- User-submitted Python code for analysis must **never** be executed by the backend Python interpreter.
- Code execution in the CP Arena must be isolated within dedicated temporary directories with stdout/stderr buffers capped (50 KB stdout, 20 KB stderr).
- Database credentials and API keys (e.g., `GEMINI_API_KEYS`) must be stored in `.env` and never committed to source control.

### NFR-3: Reliability & Robustness
- In the event of a Gemini API outage, network failure, or missing API key, the system must degrade gracefully: deterministic static analysis must continue to function normally.
- Cross-platform support: Both backend and frontend must execute seamlessly on Windows, macOS, and Linux without platform-specific crashes (e.g. `resource` module guard).

### NFR-4: Usability
- High-contrast visual interface with instant toggle between dark and light themes.
- Interactive Monaco Code Editor with synchronized line navigation and inline error markers.

---

## 5. Scope & Explicit Limitations

1. **Language Scope for Analysis**: Static analysis, ML vulnerability scoring, and AI auto-fixes currently target **Python (.py)** source code.
2. **Multi-File Repositories**: CodeForge focuses on single-file analysis (up to 200 KB). Full repository graph analysis across circular packages is out of current scope.
3. **Statistical Uncertainty**: ML predictions are probabilistic estimations of code patterns and can never be marked as deterministically `Validated`.
