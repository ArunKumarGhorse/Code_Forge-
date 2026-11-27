# CodeForge Development Guidelines & Workflow

This document provides developer onboarding instructions, coding standards, testing procedures, Git practices, and troubleshooting tips for contributing to **CodeForge**.

---

## 1. Prerequisites & Environment Setup

### Required Tools
- **Python**: Version `3.9` through `3.13` (Ensure `python` or `py` is accessible in PATH).
- **Node.js**: Version `18.0.0+` and `npm` (`v9+`).
- **Git**: For version control.
- *(Optional for CP Arena)*: `g++` / `clang++` for C++, `gcc` / `clang` for C, `javac` for Java.

### Fast Launch (All-In-One)
To verify dependencies and start both servers immediately:
```cmd
# Windows (Double-click or run)
start.bat

# Cross-platform
python start.py
```

### Manual Environment Initialization
#### Backend
```bash
cd codeforge-backend

# 1. Create and activate virtual environment (optional but recommended)
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Unix/macOS:
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create .env from template
cp .env.example .env
# Edit .env and supply your GEMINI_API_KEYS (comma-separated, optional for local non-AI testing)

# 4. Run database migrations
python manage.py migrate

# 5. Start dev server
python manage.py runserver 127.0.0.1:8000
```

#### Frontend
```bash
cd frontend

# 1. Install npm packages
npm install

# 2. Run Vite development server
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## 2. Project Architecture & Coding Standards

### 2.1 Python / Backend Standards
- **PEP 8 Compliance**: Follow standard Python conventions (4 spaces indentation, snake_case functions/variables, PascalCase classes).
- **Type Annotations**: Use `typing` (`Optional`, `Dict`, `List`, `Any`, `Tuple`) on all public helper functions.
- **Cross-Platform Safety**:
  - Never import Unix-only modules directly (e.g. `import resource`). Use conditional fallback:
    ```python
    try:
        import resource
    except ImportError:
        resource = None
    ```
  - Always use `pathlib.Path` or `os.path.join` for file path resolution instead of hardcoded forward/backward slashes.
- **REST Framework Conventions**:
  - Return consistent JSON payloads (`{"error": "..."}` with appropriate HTTP status codes like `400`, `404`, `500`).
  - Serializers must specify explicit `fields` or `exclude` in `Meta`.

### 2.2 JavaScript / React Frontend Standards
- **Functional Components & Hooks**: Use React functional components with `useState`, `useEffect`, `useCallback`, `useMemo`.
- **CSS Variable Design System**: Do not hardcode arbitrary hex colors in component styles. Reference the design tokens in `index.css`:
  - Surfaces: `var(--surface)`, `var(--surface2)`
  - Text: `var(--text)`, `var(--text-muted)`
  - Accents: `var(--accent)`, `var(--crit)`, `var(--ok)`
- **Icons**: Import exclusively from `lucide-react`.
- **Monaco Editor Conventions**:
  - Keep editor height and resize behavior responsive.
  - Sync editor markers with `monaco.editor.setModelMarkers`.

---

## 3. Testing Procedures

### 3.1 Backend Automated Tests
CodeForge includes an automated test suite covering static analysis pipelines, ML prediction, AST slicing, diff creation, honest validation, and compiler API endpoints:

```bash
cd codeforge-backend
python manage.py test analysis
```

To run a specific test case:
```bash
python manage.py test analysis.tests.CodeForgePipelineTests.test_honest_validation_syntax_error
```

### 3.2 Frontend Build & Lint Verification
To verify the production build and catch JSX/JS bundling errors:
```bash
cd frontend
npm run build
```

---

## 4. Git Workflow & Contribution Guidelines

### 4.1 Branching Strategy
- `main`: Production-ready, deployable code.
- `feature/<feature-name>`: New capabilities (e.g. `feature/ast-complexity-enhancement`).
- `bugfix/<issue-name>`: Targeted bug fixes (e.g. `bugfix/windows-subprocess-pipe`).

### 4.2 Conventional Commit Messages
Format commit messages with standard conventional prefixes:
- `feat: add Java compiler support to CP arena`
- `fix: handle Windows platform import for resource tracking`
- `docs: update ARCHITECTURE.md and DESIGN.md`
- `style: refine Monaco editor dark theme border contrast`
- `test: add unit tests for AST fix splicing`

### 4.3 Definition of Done (DoD)
Before submitting a pull request:
1. `python manage.py check` reports 0 issues.
2. `python manage.py test analysis` passes.
3. `npm run build` completes without errors.
4. No sensitive secrets or API keys are committed in code or git history.
5. Relevant documentation in `docs/` is updated.

---

## 5. Troubleshooting & Common Issues

| Issue / Error | Cause | Resolution |
|---|---|---|
| `npm.ps1 cannot be loaded because running scripts is disabled` | Windows PowerShell execution policy restriction. | Run `npm.cmd` explicitly or launch via `start.bat` / `start.py` which bypasses this restriction. |
| `ModuleNotFoundError: No module named 'resource'` | The `resource` module is Unix-only. | Wrap with `try: import resource except ImportError: resource = None` as implemented in `compiler.py`. |
| `pip install numpy fails building wheel` | Exact pinned version has no pre-built wheel for your Python version. | Use relaxed constraints in `requirements.txt` (`numpy>=1.24.0`, `scipy>=1.10.0`). |
| `AIError: GEMINI_API_KEY is missing` | `.env` has no key or hasn't been copied. | Ensure `.env` exists in `codeforge-backend/` with `GEMINI_API_KEY=your_key`. |
| Port `8000` or `5173` already in use | Another server instance is running. | Close background Python/Node processes or specify alternate port (`manage.py runserver 8001`). |
