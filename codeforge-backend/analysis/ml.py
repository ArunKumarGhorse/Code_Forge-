import ast
import os
import warnings

try:
    import joblib
except ImportError:
    joblib = None

try:
    import numpy as np
except ImportError:
    np = None

_MODEL = None
_THRESHOLD = 0.50

# Suppress sklearn unpickling minor version notice
warnings.filterwarnings("ignore", category=UserWarning, module="sklearn")


def _load():
    global _MODEL
    if _MODEL is None:
        model_path = os.path.join(os.path.dirname(__file__), "model.joblib")
        if joblib is not None and os.path.exists(model_path):
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    loaded = joblib.load(model_path)
                if isinstance(loaded, dict) and "model" in loaded:
                    _MODEL = loaded["model"]
                else:
                    _MODEL = loaded
            except Exception:
                # If scikit-learn / scipy native C-extensions are blocked by OS Application Control policy
                _MODEL = "AST_RULE_CLASSIFIER"
        else:
            _MODEL = "AST_RULE_CLASSIFIER"
    return _MODEL


def extract_ast_features(func_node, snippet_text: str):
    """
    Extracts 13 AST structural and syntactic risk indicators from a Python function:
    0: SQL patterns / keywords
    1: Dynamic code execution (eval, exec, compile)
    2: Subprocess execution & shell commands
    3: File operations
    4: Network & HTTP socket calls
    5: Cryptographic hashing / weak random
    6: Empty / swallowed exception handlers
    7: Hardcoded secrets & credential identifiers
    8: Unsafe deserialization (pickle, marshal)
    9: Reflection / dynamic attribute access
    10: Assert statements used in logic
    11: String interpolation / formatting with dynamic vars
    12: High branch / cyclomatic complexity (>= 3 branches)
    """
    features = [0.0] * 13
    code_lower = snippet_text.lower()
    call_names = {c.id for c in ast.walk(func_node) if isinstance(c, ast.Name)}

    # 0: SQL keywords
    sql_patterns = ["select ", "insert into", "update ", "delete from", "drop table", " where "]
    if any(p in code_lower for p in sql_patterns):
        features[0] = 1.0

    # 1: exec / eval / compile
    if any(name in {"eval", "exec", "compile", "__import__"} for name in call_names):
        features[1] = 1.0

    # 2: subprocess / shell execution
    if any(name in {"system", "popen", "check_output", "subprocess", "call"} for name in call_names) or "subprocess" in code_lower:
        features[2] = 1.0

    # 3: File I/O
    if "open(" in code_lower or any(name in {"read", "write"} for name in call_names):
        features[3] = 1.0

    # 4: Network calls
    if any(w in code_lower for w in ["requests.", "urllib", "socket.", "httpx", "aiohttp"]):
        features[4] = 1.0

    # 5: Crypto / random
    if any(w in code_lower for w in ["md5", "sha1", "des", "random."]):
        features[5] = 1.0

    # 6: Empty exception handler
    for sub in ast.walk(func_node):
        if isinstance(sub, ast.ExceptHandler):
            if len(sub.body) == 1 and isinstance(sub.body[0], ast.Pass):
                features[6] = 1.0
                break

    # 7: Sensitive identifiers & hardcoded secrets
    secret_terms = ["password", "secret", "api_key", "token", "private_key"]
    for sub in ast.walk(func_node):
        if isinstance(sub, ast.Assign):
            for t in sub.targets:
                if isinstance(t, ast.Name) and any(s in t.id.lower() for s in secret_terms):
                    features[7] = 1.0
                    break

    # 8: Unsafe deserialization
    if any(w in code_lower for w in ["pickle.", "yaml.load", "marshal.", "shelve."]):
        features[8] = 1.0

    # 9: Dynamic reflection
    if any(name in {"getattr", "setattr", "delattr", "globals", "locals"} for name in call_names):
        features[9] = 1.0

    # 10: Assert in business logic
    if any(isinstance(sub, ast.Assert) for sub in ast.walk(func_node)):
        features[10] = 1.0

    # 11: String interpolation
    if ("%" in code_lower or "f\"" in code_lower or "f'" in code_lower) and ("{" in code_lower or "%s" in code_lower):
        features[11] = 1.0

    # 12: High cyclomatic branching
    branches = sum(1 for sub in ast.walk(func_node) if isinstance(sub, (ast.If, ast.For, ast.While, ast.Try)))
    if branches >= 3:
        features[12] = 1.0

    return features


def _score_ast_features(features):
    """
    Fallback deterministic scorer based on the 13 AST structural risk indicators
    when scikit-learn C-extensions are unavailable or blocked by OS policy.
    """
    weights = [0.35, 0.40, 0.45, 0.15, 0.15, 0.15, 0.15, 0.35, 0.45, 0.20, 0.10, 0.15, 0.10]
    raw_risk = sum(f * w for f, w in zip(features, weights))
    p_vuln = min(0.99, max(0.01, round(raw_risk, 2)))
    p_safe = round(1.0 - p_vuln, 2)
    return [p_safe, p_vuln]


def ml_findings(code: str):
    """
    Parses Python code into an AST, extracts 13 structural features for each function,
    runs inference through the RandomForestClassifier model (with graceful AST fallback),
    and returns:
    [(function_name, start_line, vulnerability_probability)]
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []

    lines = code.splitlines()
    funcs = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    if not funcs:
        return []

    model = _load()
    findings = []

    for n in funcs:
        snippet = "\n".join(lines[n.lineno - 1:n.end_lineno])
        feats = extract_ast_features(n, snippet)

        probs = None
        if model != "AST_RULE_CLASSIFIER" and hasattr(model, "predict_proba"):
            try:
                if np is not None:
                    X = np.array([feats], dtype=np.float64)
                    probs = model.predict_proba(X)[0]
            except Exception:
                probs = None

        if probs is None:
            probs = _score_ast_features(feats)

        try:
            p_safe = float(probs[0])
            p_vuln = round(1.0 - p_safe, 2)
            if p_vuln >= _THRESHOLD:
                findings.append((n.name, n.lineno, float(p_vuln)))
        except Exception:
            pass

    return findings
