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
                _MODEL = loaded["model"] if isinstance(loaded, dict) and "model" in loaded else loaded
            except Exception:
                # Fallback when native sklearn C-extensions are unavailable or blocked
                _MODEL = "AST_RULE_CLASSIFIER"
        else:
            _MODEL = "AST_RULE_CLASSIFIER"
    return _MODEL


def extract_ast_features(func_node, snippet_text: str):
    features = [0.0] * 13
    code_lower = snippet_text.lower()
    call_names = {c.id for c in ast.walk(func_node) if isinstance(c, ast.Name)}

    if any(p in code_lower for p in ["select ", "insert into", "update ", "delete from", "drop table", " where "]):
        features[0] = 1.0
    if any(name in {"eval", "exec", "compile", "__import__"} for name in call_names):
        features[1] = 1.0
    if any(name in {"system", "popen", "check_output", "subprocess", "call"} for name in call_names) or "subprocess" in code_lower:
        features[2] = 1.0
    if "open(" in code_lower or any(name in {"read", "write"} for name in call_names):
        features[3] = 1.0
    if any(w in code_lower for w in ["requests.", "urllib", "socket.", "httpx", "aiohttp"]):
        features[4] = 1.0
    if any(w in code_lower for w in ["md5", "sha1", "des", "random."]):
        features[5] = 1.0

    for sub in ast.walk(func_node):
        if isinstance(sub, ast.ExceptHandler) and len(sub.body) == 1 and isinstance(sub.body[0], ast.Pass):
            features[6] = 1.0
            break

    secret_terms = ["password", "secret", "api_key", "token", "private_key"]
    for sub in ast.walk(func_node):
        if isinstance(sub, ast.Assign):
            for t in sub.targets:
                if isinstance(t, ast.Name) and any(s in t.id.lower() for s in secret_terms):
                    features[7] = 1.0
                    break

    if any(w in code_lower for w in ["pickle.", "yaml.load", "marshal.", "shelve."]):
        features[8] = 1.0
    if any(name in {"getattr", "setattr", "delattr", "globals", "locals"} for name in call_names):
        features[9] = 1.0
    if any(isinstance(sub, ast.Assert) for sub in ast.walk(func_node)):
        features[10] = 1.0
    if ("%" in code_lower or "f\"" in code_lower or "f'" in code_lower) and ("{" in code_lower or "%s" in code_lower):
        features[11] = 1.0
    if sum(1 for sub in ast.walk(func_node) if isinstance(sub, (ast.If, ast.For, ast.While, ast.Try))) >= 3:
        features[12] = 1.0

    return features


def _score_ast_features(features):
    weights = [0.35, 0.40, 0.45, 0.15, 0.15, 0.15, 0.15, 0.35, 0.45, 0.20, 0.10, 0.15, 0.10]
    p_vuln = min(0.99, max(0.01, round(sum(f * w for f, w in zip(features, weights)), 2)))
    return [round(1.0 - p_vuln, 2), p_vuln]


def ml_findings(code: str):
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
        if model != "AST_RULE_CLASSIFIER" and hasattr(model, "predict_proba") and np is not None:
            try:
                probs = model.predict_proba(np.array([feats], dtype=np.float64))[0]
            except Exception:
                probs = None

        if probs is None:
            probs = _score_ast_features(feats)

        try:
            p_vuln = round(1.0 - float(probs[0]), 2)
            if p_vuln >= _THRESHOLD:
                findings.append((n.name, n.lineno, float(p_vuln)))
        except Exception:
            pass

    return findings
