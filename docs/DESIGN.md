# CodeForge Design System & UI/UX Guidelines

This document details the visual identity, design tokens, UI component specifications, layout architecture, typography, and accessibility standards for the **CodeForge** user interface.

---

## 1. Design Philosophy

CodeForge is engineered for software developers, competitive programmers, and security auditors. The design balances high data density with visual clarity, utilizing a developer-centric aesthetic inspired by modern IDEs, glassmorphic surfaces, and high-contrast status accents.

### Core Principles
- **Clarity Over Clutter**: Complex AST and static analysis results are structured into digestible, hierarchical panels.
- **Immediate Feedback**: Actions (scanning, generating fixes, compiling, running testcases) display instantaneous visual indicators and step progress.
- **Honest Visual Status**: Findings are clearly differentiated: deterministic static flaws, statistical ML predictions, and validated vs unvalidated fixes each have distinct visual cues.
- **Theme Parity**: Both Dark and Light themes maintain consistent contrast, legibility, and syntax highlighting harmony.

---

## 2. Color Palette & Theme Tokens

CodeForge uses CSS custom properties defined in `frontend/src/index.css` supporting dynamic switching between `light` and `dark` themes.

### 2.1 Theme Comparison Table

| Token Variable | Role / Usage | Light Mode (`:root`) | Dark Mode (`[data-theme='dark']`) |
|---|---|---|---|
| `--bg` | Application Background | `#f8fafc` (Slate 50) | `#090d16` (Deep Midnight) |
| `--surface` | Primary Card & Sidebar Surface | `#ffffff` (Pure White) | `#0f172a` (Slate 900) |
| `--surface2` | Secondary Inputs & Wells | `#f1f5f9` (Slate 100) | `#1e293b` (Slate 800) |
| `--surface3` | Hover States & Subtle Borders | `#e2e8f0` (Slate 200) | `#334155` (Slate 700) |
| `--border` | Dividers & Component Borders | `#e2e8f0` | `rgba(255, 255, 255, 0.09)` |
| `--border-focus` | Active / Focused Input Border | `#10b981` (Emerald 500) | `#10b981` (Emerald 500) |
| `--text` | Primary Body & Header Text | `#0f172a` (Slate 900) | `#f8fafc` (Slate 50) |
| `--text-muted` | Secondary Labels & Descriptions | `#64748b` (Slate 500) | `#94a3b8` (Slate 400) |
| `--text-dim` | Placeholder & Disabled Text | `#94a3b8` (Slate 400) | `#64748b` (Slate 500) |
| `--accent` | Brand Emerald Primary | `#059669` (Emerald 600) | `#10b981` (Emerald 500) |
| `--cyan` | Informational & Compiler Accent | `#0284c7` (Sky 600) | `#38bdf8` (Sky 400) |
| `--purple` | AI Fix & Machine Learning Accent | `#7c3aed` (Violet 600) | `#a855f7` (Purple 500) |

### 2.2 Severity & Verdict Status Colors

| Severity / Verdict | Solid Color Token | Soft Background Token | Semantic Meaning |
|---|---|---|---|
| **Critical** | `--crit: #ef4444` / `#f87171` | `--crit-soft: rgba(239, 68, 68, 0.14)` | Fatal syntax errors, SQL injection, RCE vulnerabilities |
| **High** | `--high: #f97316` / `#fb923c` | `--high-soft: rgba(249, 115, 22, 0.14)` | High-risk security smells, dangerous subprocess execution |
| **Medium** | `--med: #eab308` / `#facc15` | `--med-soft: rgba(234, 179, 8, 0.14)` | Deprecated syntax, complexity warnings, dead code |
| **Low** | `--low: #3b82f6` / `#60a5fa` | `--low-soft: rgba(59, 130, 246, 0.14)` | PEP8 formatting, style suggestions, unused imports |
| **Validated / Accepted** | `--ok: #10b981` / `#34d399` | `--ok-soft: rgba(16, 185, 129, 0.14)` | Passed all testcases, verified safe fix |

### 2.3 Code Diff Colors
- **Additions (`+`)**: Light: `#dcfce7` (Text: `#166534`) | Dark: `rgba(16, 185, 129, 0.2)` (Text: `#6ee7b7`)
- **Deletions (`-`)**: Light: `#fee2e2` (Text: `#991b1b`) | Dark: `rgba(239, 68, 68, 0.2)` (Text: `#fca5a5`)

---

## 3. Typography & Spacing

### 3.1 Font Stacks
- **UI & Headings**: `'Plus Jakarta Sans', 'Inter', system-ui, -apple-system, sans-serif`
  - Weights: `400` (Regular), `500` (Medium), `600` (Semi-bold), `700` (Bold), `800` (Extra-bold).
- **Code, Editors & Metrics**: `'IBM Plex Mono', 'Fira Code', ui-monospace, monospace`
  - Features: Ligatures enabled for clean programming representation (`!=`, `==`, `=>`).

### 3.2 Spacing & Radii
- **Base Grid**: 4px / 8px incremental scale (`4px`, `8px`, `12px`, `16px`, `24px`, `32px`, `48px`).
- **Border Radii**:
  - Small elements (Badges, tags): `6px`
  - Buttons & Inputs: `8px`
  - Cards & Panels: `12px` to `16px`
  - Modals & Hero containers: `20px`

### 3.3 Elevation & Shadows
- `--shadow-sm`: `0 1px 3px rgba(0, 0, 0, 0.2)`
- `--shadow-md`: `0 4px 14px rgba(0, 0, 0, 0.3)`
- `--shadow-lg`: `0 20px 25px -5px rgba(0, 0, 0, 0.5)`
- `--shadow-glow`: `0 0 25px rgba(16, 185, 129, 0.25)`

---

## 4. Component Library Specifications

### 4.1 Navigation Bar (`App.jsx`)
- Fixed top navigation with subtle backdrop blur (`backdrop-filter: blur(12px)`).
- Left: Brand icon (Hammer/Forge) with gradient text logo.
- Center: Tab navigation items (`Dashboard`, `New Analysis`, `Results`, `Compiler Arena`, `History`, `Chatbot`).
- Right: Theme toggle (Sun/Moon icons) and User Authentication / Profile avatar pill.

### 4.2 Code Editor Integration (Monaco Editor)
- Synchronized theme (`vs-dark` in dark mode, `vs` in light mode).
- Inline error markers:
  - Squiggle decorations placed at the exact lines flagged by Ruff or Bandit.
  - Hovering a marker displays the rule ID and message.
- Synchronized click-to-line navigation: Clicking any issue in the issue drawer immediately scrolls and centers Monaco to the affected line.

### 4.3 Unified Diff Viewer (`Results.jsx`)
- Displays side-by-side or inline unified diffs (`+` green, `-` red).
- Header bar includes:
  - Validation Status pill (`Validated`, `Validation incomplete`, `Validation failed`).
  - Action buttons:
    - **Apply Fix**: Slices the fixed snippet into the editor code in real time and updates the database.
    - **Reject**: Marks the fix discarded.
    - **Ignore**: Dismisses the finding.

### 4.4 Competitive Programming Arena (`Compiler.jsx`)
- **Language Selector Bar**: Tabs for Python 3, C++, C, JavaScript, Java with compiler availability detection.
- **Problem Template Presets**: Quick loader for classic CP challenges (Two Sum, Kadane's Algorithm, Valid Parentheses).
- **Custom Testcases Matrix**:
  - Add / edit / delete stdin inputs and expected outputs.
  - Run Single Test or Run All Tests with status pills (`Accepted`, `Wrong Answer`, `Runtime Error`, `TLE`).
- **Complexity HUD Card**:
  - Visual gauge for Time ($O(N)$) and Space Complexity ($O(1)$).
  - Feasibility assessment badge (e.g., *Passed constraints for $N = 10^5$ within 1.0s*).

### 4.5 Analytics Dashboard (`Dashboard.jsx`)
- 4 Summary metric KPI cards (Total Scans, Issues Detected, Auto-Fixes Applied, Success Rate).
- Interactive charts:
  - Severity breakdown (Bar / Donut distribution).
  - Detection source ratio (Deterministic Static vs ML-predicted).
- Recent scans data table with status badges and quick re-open triggers.

---

## 5. Responsive Layout & Breakpoints

| Breakpoint | Width | Behavior |
|---|---|---|
| **Mobile (`sm`)** | $< 768\text{px}$ | Stacked layouts, bottom sheet issue drawers, collapsible sidebar, touch-optimized button targets ($\ge 44\text{px}$). |
| **Tablet (`md`)** | $768\text{px} - 1024\text{px}$ | Split 40/60 view for Monaco editor and issue inspector, horizontal scrolling for CP testcase tables. |
| **Desktop (`lg` / `xl`)** | $> 1024\text{px}$ | Full dual-pane split view, Monaco editor alongside real-time diff and explanation panels, persistent metrics sidebar. |

---

## 6. Accessibility (a11y) Standards

- **Contrast Compliance**: Text-to-background contrast ratio meets WCAG 2.1 AA standard ($\ge 4.5:1$ for normal text, $\ge 3:1$ for large text).
- **Keyboard Navigation**: Full tab navigation across form inputs, editor controls, and action buttons. Focus states feature high-visibility outlines (`--border-focus: #10b981`).
- **Screen Reader Support**: Semantic HTML tags (`<header>`, `<main>`, `<nav>`, `<aside>`, `<button>`) with `aria-label` attributes on icon-only buttons.
