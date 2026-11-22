import ast
import json
import os
import re
try:
    import resource
except ImportError:
    resource = None
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from typing import Any, Dict, List, Optional

try:
    import resource
except ImportError:  # Windows
    resource = None

LANGUAGE = {
    "id": "python",
    "name": "Python 3",
    "version": "3.9+",
    "extension": ".py",
    "monaco": "python",
}

SUPPORTED_LANGUAGES = {
    "python": {
        "id": "python",
        "name": "Python 3",
        "version": "3.9+",
        "extension": ".py",
        "monaco": "python",
        "is_compiled": False,
        "available": True,
    },
    "cpp": {
        "id": "cpp",
        "name": "C++ (C++17)",
        "version": "Clang / G++ C++17",
        "extension": ".cpp",
        "monaco": "cpp",
        "is_compiled": True,
        "available": bool(shutil.which("g++") or shutil.which("clang++")),
    },
    "c": {
        "id": "c",
        "name": "C (C11)",
        "version": "Clang / GCC C11",
        "extension": ".c",
        "monaco": "c",
        "is_compiled": True,
        "available": bool(shutil.which("gcc") or shutil.which("clang")),
    },
    "javascript": {
        "id": "javascript",
        "name": "JavaScript (Node.js)",
        "version": "Node.js v20+",
        "extension": ".js",
        "monaco": "javascript",
        "is_compiled": False,
        "available": bool(shutil.which("node")),
    },
    "java": {
        "id": "java",
        "name": "Java",
        "version": "Java 17+",
        "extension": ".java",
        "monaco": "java",
        "is_compiled": True,
        "available": bool(shutil.which("javac")),
    },
}

CODE_TEMPLATE = '''import sys

def solve():
    data = sys.stdin.read().split()
    if not data:
        print("CodeForge Compiler Ready")
        return
    print(f"Read {len(data)} tokens")

if __name__ == "__main__":
    solve()
'''

CODE_TEMPLATES = {
    "python": CODE_TEMPLATE,
    "cpp": """#include <iostream>
using namespace std;

int main() {
    cout << "CodeForge C++ Ready" << endl;
    return 0;
}
""",
    "c": """#include <stdio.h>

int main() {
    printf("CodeForge C Ready\\n");
    return 0;
}
""",
    "javascript": """console.log("CodeForge JavaScript Ready");
""",
    "java": """public class Main {
    public static void main(String[] args) {
        System.out.println("CodeForge Java Ready");
    }
}
""",
}

PROBLEM_PRESETS = [
    {
        "id": "two_sum",
        "title": "Two Sum",
        "difficulty": "Easy",
        "description": "Given an array of integers `nums` and an integer `target`, "
                       "return indices of the two numbers such that they add up to `target`.",
        "input_format": "Line 1: N target\nLine 2: N space-separated integers",
        "template": '''import sys

def two_sum():
    tokens = sys.stdin.read().split()
    if not tokens:
        return
    n, target = int(tokens[0]), int(tokens[1])
    nums = [int(x) for x in tokens[2:2 + n]]

    seen = {}
    for i, num in enumerate(nums):
        if target - num in seen:
            print(f"{seen[target - num]} {i}")
            return
        seen[num] = i
    print("-1 -1")

if __name__ == "__main__":
    two_sum()
''',
        "testcases": [
            {"id": 1, "name": "Case 1", "input": "4 9\n2 7 11 15", "expected_output": "0 1"},
            {"id": 2, "name": "Case 2", "input": "3 6\n3 2 4", "expected_output": "1 2"},
            {"id": 3, "name": "Case 3", "input": "2 6\n3 3", "expected_output": "0 1"},
        ],
    },
    {
        "id": "max_subarray",
        "title": "Maximum Subarray (Kadane's Algorithm)",
        "difficulty": "Medium",
        "description": "Given an integer array `nums`, find the subarray with the largest sum, "
                       "and return its sum.",
        "input_format": "Line 1: N\nLine 2: N space-separated integers",
        "template": '''import sys

def max_subarray():
    tokens = sys.stdin.read().split()
    if not tokens:
        return
    n = int(tokens[0])
    nums = [int(x) for x in tokens[1:1 + n]]

    current = best = nums[0]
    for x in nums[1:]:
        current = max(x, current + x)
        best = max(best, current)
    print(best)

if __name__ == "__main__":
    max_subarray()
''',
        "testcases": [
            {"id": 1, "name": "Case 1", "input": "9\n-2 1 -3 4 -1 2 1 -5 4", "expected_output": "6"},
            {"id": 2, "name": "Case 2", "input": "1\n1", "expected_output": "1"},
            {"id": 3, "name": "Case 3", "input": "5\n5 4 -1 7 8", "expected_output": "23"},
        ],
    },
    {
        "id": "valid_parentheses",
        "title": "Valid Parentheses",
        "difficulty": "Easy",
        "description": "Given a string containing just the characters '(', ')', '{', '}', '[' and ']', "
                       "determine if the input string is valid.",
        "input_format": "Single string of bracket characters",
        "template": '''import sys

def is_valid():
    s = sys.stdin.read().strip()
    pairs = {")": "(", "}": "{", "]": "["}
    stack = []
    for ch in s:
        if ch in pairs:
            if not stack or stack.pop() != pairs[ch]:
                print("false")
                return
        else:
            stack.append(ch)
    print("true" if not stack else "false")

if __name__ == "__main__":
    is_valid()
''',
        "testcases": [
            {"id": 1, "name": "Case 1", "input": "()[]{}", "expected_output": "true"},
            {"id": 2, "name": "Case 2", "input": "(]", "expected_output": "false"},
            {"id": 3, "name": "Case 3", "input": "([{}])", "expected_output": "true"},
        ],
    },
]


# ---------------------------------------------------------------------------
# Execution
# ---------------------------------------------------------------------------

def _peak_memory_mb() -> float:
    """Peak RSS of child processes in MB (0.0 where unsupported)."""
    if resource is None:
        return 0.0
    rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    # macOS reports bytes, Linux reports kilobytes
    return round(rss / (1024 * 1024 if sys.platform == "darwin" else 1024), 2)


    if not cfg["is_compiled"]:
        return {"success": True, "executable": source_file}

    if language == "cpp":
        exe_file = os.path.join(workdir, "program")
        compiler = shutil.which("g++") or shutil.which("clang++")
        if not compiler:
            return {"success": False, "error": "No C++ compiler (g++ or clang++) found on system."}
        cmd = [compiler, "-O2", "-std=c++17", "-Wall", source_file, "-o", exe_file]
        res = subprocess.run(cmd, capture_output=True, text=True, cwd=workdir)
        if res.returncode != 0:
            return {
                "success": False,
                "error": res.stderr or "Compilation failed without output.",
                "status": "COMPILATION_ERROR"
            }
        return {"success": True, "executable": exe_file}

    elif language == "c":
        exe_file = os.path.join(workdir, "program")
        compiler = shutil.which("gcc") or shutil.which("clang")
        if not compiler:
            return {"success": False, "error": "No C compiler (gcc or clang) found on system."}
        cmd = [compiler, "-O2", "-std=c11", "-Wall", source_file, "-o", exe_file]
        res = subprocess.run(cmd, capture_output=True, text=True, cwd=workdir)
        if res.returncode != 0:
            return {
                "success": False,
                "error": res.stderr or "Compilation failed without output.",
                "status": "COMPILATION_ERROR"
            }
        return {"success": True, "executable": exe_file}

    elif language == "java":
        javac = shutil.which("javac")
        if not javac:
            return {"success": False, "error": "JDK javac compiler not found on system. Please select Python, C++, C, or JavaScript."}
        res = subprocess.run([javac, source_file], capture_output=True, text=True, cwd=workdir)
        if res.returncode != 0:
            return {
                "success": False,
                "error": res.stderr or "Java compilation failed.",
                "status": "COMPILATION_ERROR"
            }
        # Java class name without .java
        class_name = os.path.splitext(os.path.basename(source_file))[0]
        return {"success": True, "executable": class_name, "is_java": True}

    return {"success": True, "executable": source_file}


def execute_binary(
    workdir: str,
    language: str,
    executable: str,
    stdin_data: str = "",
    timeout: float = 3.0,
    is_java: bool = False
) -> Dict[str, Any]:
    """Runs a prepared binary/script against stdin with timeout and resource tracking."""
    if is_java or language == "java":
        java_bin = shutil.which("java") or "java"
        cmd = [java_bin, "-cp", workdir, executable]
    elif language == "python":
        cmd = [sys.executable, "-u", executable]
    elif language == "javascript":
        node_bin = shutil.which("node") or "node"
        cmd = [node_bin, executable]
    else:
        # C or C++ binary
        cmd = [executable]

    start_rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss if resource else 0
    start_time = time.perf_counter()

    try:
        proc = subprocess.run(
            [sys.executable, "-u", path],
            input=stdin, capture_output=True, text=True,
            timeout=timeout, cwd=os.path.dirname(path),
        )
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        end_rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss if resource else 0
        mem_mb = _get_max_rss_mb(end_rss if end_rss > 0 else (start_rss or 1024 * 1024 * 4)) if resource else 2.5

        stdout = proc.stdout
        stderr = proc.stderr

        # Truncate if gigantic
        if len(stdout) > 50000:
            stdout = stdout[:50000] + "\n... [Output truncated to 50KB]"
        if len(stderr) > 20000:
            stderr = stderr[:20000] + "\n... [Stderr truncated]"

        if proc.returncode != 0:
            return {
                "status": "RUNTIME_ERROR",
                "returncode": proc.returncode,
                "stdout": stdout,
                "stderr": stderr,
                "time_ms": elapsed_ms,
                "memory_mb": max(mem_mb, 1.2),
            }

        return {
            "status": "SUCCESS",
            "returncode": 0,
            "stdout": stdout,
            "stderr": stderr,
            "time_ms": elapsed_ms,
            "memory_mb": max(mem_mb, 1.2),
        }

    except subprocess.TimeoutExpired:
        return {
            "status": "TLE", "stdout": "",
            "stderr": f"Time Limit Exceeded: surpassed {timeout}s.",
            "time_ms": round(timeout * 1000, 2), "memory_mb": 0.0,
        }
    except Exception as e:
        return {
            "status": "RUNTIME_ERROR", "stdout": "", "stderr": str(e),
            "time_ms": round((time.perf_counter() - start) * 1000, 2), "memory_mb": 0.0,
        }

    stdout, stderr = proc.stdout, proc.stderr
    if len(stdout) > 50000:
        stdout = stdout[:50000] + "\n... [Output truncated to 50KB]"
    if len(stderr) > 20000:
        stderr = stderr[:20000] + "\n... [Stderr truncated]"

    return {
        "status": "SUCCESS" if proc.returncode == 0 else "RUNTIME_ERROR",
        "stdout": stdout,
        "stderr": stderr,
        "time_ms": round((time.perf_counter() - start) * 1000, 2),
        "memory_mb": _peak_memory_mb(),
    }


def run_code(
    code: str,
    stdin: str = "",
    testcases: Optional[List[Dict[str, Any]]] = None,
    timeout: float = 3.0,
) -> Dict[str, Any]:
    """Run code once on `stdin`, or judge it against `testcases`."""
    # Syntax errors are reported up front, like a compile step.
    try:
        compile(code, "Main.py", "exec")
    except SyntaxError as e:
        msg = f"SyntaxError: {e.msg} (line {e.lineno})"
        return {
            "verdict": "Compilation Error", "status": "COMPILATION_ERROR",
            "compile_error": msg, "stdout": "", "stderr": msg,
            "time_ms": 0.0, "memory_mb": 0.0,
        }

    with tempfile.TemporaryDirectory() as workdir:
        path = os.path.join(workdir, "Main.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(code)

        # Single run
        if not testcases:
            res = execute(path, stdin, timeout)
            verdict = "Completed" if res["status"] == "SUCCESS" else res["status"].replace("_", " ").title()
            return {"verdict": verdict, **res}

        # Judge mode
        results, passed_count, total_time, max_mem = [], 0, 0.0, 0.0
        first_fail = None

        for idx, tc in enumerate(testcases):
            expected = tc.get("expected_output") or ""
            res = execute(path, tc.get("input", ""), timeout)
            status = res["status"]

            if status == "SUCCESS":
                status = "PASSED" if not expected or res["stdout"].strip() == expected.strip() else "WRONG_ANSWER"
            elif status == "TLE":
                status = "TIME_LIMIT_EXCEEDED"

            passed = status == "PASSED"
            passed_count += passed
            if not passed and first_fail is None:
                first_fail = status

            total_time += res["time_ms"]
            max_mem = max(max_mem, res["memory_mb"])
            results.append({
                "id": tc.get("id", idx + 1),
                "name": tc.get("name", f"Case {idx + 1}"),
                "input": tc.get("input", ""),
                "expected_output": expected,
                "actual_output": res["stdout"],
                "stderr": res["stderr"],
                "status": status,
                "passed": passed,
                "time_ms": res["time_ms"],
                "memory_mb": res["memory_mb"],
            })

        if passed_count == len(testcases):
            verdict = "Accepted"
        elif first_fail == "TIME_LIMIT_EXCEEDED":
            verdict = "Time Limit Exceeded"
        elif first_fail == "RUNTIME_ERROR":
            verdict = "Runtime Error"
        else:
            verdict = "Wrong Answer"

        return {
            "verdict": verdict,
            "status": "PASSED" if verdict == "Accepted" else "FAILED",
            "total_tests": len(testcases),
            "passed_tests": passed_count,
            "failed_tests": len(testcases) - passed_count,
            "total_time_ms": round(total_time, 2),
            "max_memory_mb": round(max_mem, 2),
            "results": results,
        }


# ---------------------------------------------------------------------------
# Complexity analysis
# ---------------------------------------------------------------------------

class ComplexityVisitor(ast.NodeVisitor):
    """Collects loop depth, recursion, sorting and data-structure usage."""

    HASH_NAMES = {"set", "dict", "defaultdict", "Counter", "deque", "heapq"}

    def __init__(self):
        self.max_depth = 0
        self.depth = 0
        self.fn_stack = []
        self.recursive_calls = {}
        self.has_sort = False
        self.has_matrix = False
        self.has_hash = False

    def _enter_loop(self, node, levels=1):
        self.depth += levels
        self.max_depth = max(self.max_depth, self.depth)
        self.generic_visit(node)
        self.depth -= levels

    visit_For = visit_While = _enter_loop

    def _comprehension(self, node):
        self._enter_loop(node, len(node.generators))

    visit_ListComp = visit_SetComp = visit_DictComp = visit_GeneratorExp = _comprehension

    def visit_FunctionDef(self, node):
        self.fn_stack.append(node.name)
        self.recursive_calls.setdefault(node.name, 0)
        self.generic_visit(node)
        self.fn_stack.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Call(self, node):
        func = node.func
        name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else None

        if name and self.fn_stack and name == self.fn_stack[-1]:
            self.recursive_calls[name] += 1
        if name in ("sorted", "sort"):
            self.has_sort = True
        if isinstance(func, ast.Name) and name in self.HASH_NAMES:
            self.has_hash = True
        self.generic_visit(node)

    def visit_Dict(self, node):
        self.has_hash = True
        self.generic_visit(node)

    def visit_Set(self, node):
        self.has_hash = True
        self.generic_visit(node)

    def visit_List(self, node):
        if any(isinstance(e, ast.List) for e in node.elts):
            self.has_matrix = True
        self.generic_visit(node)


def analyze_static_complexity(code: str) -> Dict[str, Any]:
    """Fast AST-based complexity estimate (works offline)."""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return {"error": f"SyntaxError: {e.msg} (line {e.lineno})", "source": "Static CodeForge Analyzer"}

    v = ComplexityVisitor()
    v.visit(tree)
    branches = max(v.recursive_calls.values(), default=0)
    has_recursion = branches > 0
    has_exit = "break" in code or "return" in code

    # Time complexity
    if has_recursion and branches >= 2:
        time_c, best = "O(2^N)", "O(1)"
        why = f"Branching recursion with {branches} recursive calls per state."
    elif v.has_sort and v.max_depth <= 1:
        time_c, best = "O(N log N)", "O(N)"
        why = "Dominated by sorting, plus a linear pass."
    elif v.max_depth >= 3:
        time_c, best = f"O(N^{v.max_depth})", "O(1)"
        why = f"{v.max_depth} nested loops over the input."
    elif v.max_depth == 2:
        time_c, best = "O(N^2)", "O(N)" if "break" in code else "O(N^2)"
        why = "Two nested loops over the input."
    elif v.max_depth == 1 or (has_recursion and branches == 1):
        time_c, best = "O(N)", "O(1)" if has_exit else "O(N)"
        why = "Single linear pass (or linear recursion)."
    else:
        time_c, best = "O(1)", "O(1)"
        why = "No loops or recursion; constant-time operations."

    # Space complexity
    if v.has_matrix:
        space_c, space_why = "O(N^2)", "2D matrix / table allocated."
    elif v.has_hash:
        space_c, space_why = "O(N)", "Hash map / set / buffer proportional to input."
    elif has_recursion:
        space_c, space_why = "O(N)", "Recursive call stack frames."
    else:
        space_c, space_why = "O(1)", "Only a fixed number of scalar variables."

    # Verdict
    verdicts = {
        "O(1)": "Optimal. Runs instantly for any input size.",
        "O(N)": "Optimal. Passes a 1s limit for N up to ~10^6.",
        "O(N log N)": "Optimal. Passes a 1s limit for N up to ~10^5 to 10^6.",
        "O(N^2)": "Fine for N <= 5,000; likely TLE above ~10^4.",
    }
    verdict = verdicts.get(time_c, "Feasible only for very small N. Consider DP or memoization.")

    tips = ["Use `sys.stdin.read().split()` for fast bulk input."]
    if time_c == "O(N^2)":
        tips.append("Try a hash map or two-pointer technique to remove the inner loop.")
    if time_c == "O(2^N)":
        tips.append("Add memoization (`functools.lru_cache`) or bottom-up DP.")

    return {
        "time_complexity": time_c,
        "space_complexity": space_c,
        "best_case": best,
        "worst_case": time_c,
        "time_breakdown": why,
        "space_breakdown": space_why,
        "competitive_verdict": verdict,
        "optimizations": tips,
        "source": "Static CodeForge Analyzer",
    }


def analyze_complexity_with_ai(code: str) -> Optional[Dict[str, Any]]:
    """Optional Gemini analysis. Returns None if no key is set or the call fails."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None

    model = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
    prompt = (
        "You are a competitive programming coach. Analyze the time and space "
        f"complexity of this Python code:\n\n```python\n{code}\n```\n\n"
        "Respond with JSON only, using exactly these keys: time_complexity, "
        "space_complexity, best_case, worst_case, time_breakdown, space_breakdown, "
        "competitive_verdict (can it pass 1s for N=10^5?), optimizations (list of 1-3 tips)."
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

    try:
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        result = json.loads(text.strip().removeprefix("```json").removeprefix("```").removesuffix("```"))
        result["source"] = f"Gemini AI ({model})"
        return result
    except Exception:
        return None


def get_complexity_analysis(code: str) -> Dict[str, Any]:
    """Try AI analysis first, fall back to the static analyzer."""
    if not code or not code.strip():
        return {
            "time_complexity": "O(1)", "space_complexity": "O(1)",
            "best_case": "O(1)", "worst_case": "O(1)",
            "time_breakdown": "Empty code.", "space_breakdown": "No memory allocated.",
            "competitive_verdict": "Nothing to execute.", "optimizations": [],
            "source": "Static CodeForge Analyzer",
        }
    return analyze_complexity_with_ai(code) or analyze_static_complexity(code)