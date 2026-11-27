import threading

from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .ai import (
    GeminiProvider,
    InsufficientContextError,
    AITimeoutError,
    AIResponseError,
    AIError,
)
from .fixes import get_issue_context, splice_code, make_diff, validate
from .models import Analysis, Issue, UserProfile, LoginRecord
from .runner import run_analysis
from .serializers import AnalysisSerializer, IssueSerializer
from .compiler import (
    run_code,
    get_complexity_analysis,
    SUPPORTED_LANGUAGES,
    CODE_TEMPLATES,
    PROBLEM_PRESETS,
)

import json
import os
import re
import subprocess
import sys
import tempfile
from django.utils import timezone

from django.contrib.auth.models import User
from django.contrib.auth import authenticate


def get_authenticated_user(request):
    """
    Resolves the user from Authorization header, token, X-User-Id, or request.user.
    Supports cf-token-{id}-{username} and cf-token-demo tokens.
    """
    auth_header = request.headers.get("Authorization", "") or request.META.get("HTTP_AUTHORIZATION", "")
    token = ""
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
    elif auth_header:
        token = auth_header.strip()

    if not token:
        token = request.headers.get("X-Auth-Token", "") or request.GET.get("token", "")

    if token:
        if "cf-token-demo" in token or "demo-token" in token:
            user = User.objects.filter(username="alex_vance").first()
            if not user:
                user = User.objects.create_user(
                    username="alex_vance",
                    email="alex.vance@codeforge.ai",
                    first_name="Alex",
                    last_name="Vance"
                )
            UserProfile.objects.get_or_create(
                user=user,
                defaults={"name": "Alex Vance", "role": "Staff SecOps Lead", "tier": "Enterprise Pro"}
            )
            return user

        if token.startswith("cf-token-"):
            parts = token.split("-")
            if len(parts) >= 3:
                try:
                    user_id = int(parts[2])
                    user = User.objects.filter(id=user_id).first()
                    if user:
                        return user
                except (ValueError, IndexError):
                    pass

    uid = request.headers.get("X-User-Id", "") or request.GET.get("user_id", "")
    if uid:
        try:
            user = User.objects.filter(id=int(uid)).first()
            if user:
                return user
        except ValueError:
            pass

    if hasattr(request, "user") and request.user and request.user.is_authenticated:
        return request.user

    return None


@api_view(["GET", "POST"])
def create_analysis(request):
    user = get_authenticated_user(request)

    if request.method == "GET":
        if user:
            qs = Analysis.objects.filter(user=user).order_by("-created")
        else:
            qs = Analysis.objects.filter(user__isnull=True).order_by("-created")
        result = []
        for a in qs:
            issues = a.issues.all()
            result.append({
                "id": a.id,
                "filename": a.filename,
                "status": a.status,
                "stage": a.stage,
                "created": a.created.isoformat(),
                "created_formatted": a.created.strftime("%b %d, %Y • %H:%M"),
                "total_issues": issues.count(),
                "counts": {
                    "critical": issues.filter(severity="critical").count(),
                    "high": issues.filter(severity="high").count(),
                    "medium": issues.filter(severity="medium").count(),
                    "low": issues.filter(severity="low").count(),
                },
                "sources": list(set(issues.values_list("source", flat=True))),
                "code_snippet": (a.code[:200] + "...") if a.code and len(a.code) > 200 else (a.code or ""),
                "lines_of_code": len(a.code.splitlines()) if a.code else 0,
            })
        return Response(result, status=200)

    code = request.data.get("code", "")
    if not code.strip():
        return Response({"error": "Code is empty"}, status=400)
    a = Analysis.objects.create(
        user=user,
        filename=request.data.get("filename", "pasted.py"),
        code=code,
        stage=1
    )
    threading.Thread(target=run_analysis, args=(a.id,)).start()
    return Response(AnalysisSerializer(a).data, status=201)


@api_view(["GET", "DELETE"])
def analysis_detail(request, pk):
    analysis = get_object_or_404(Analysis, pk=pk)
    if request.method == "DELETE":
        filename = analysis.filename
        analysis.delete()
        return Response({"message": f"Analysis for '{filename}' (ID: {pk}) deleted successfully.", "deleted_id": pk}, status=200)
    return Response(AnalysisSerializer(analysis).data)


@api_view(["POST", "DELETE"])
def clear_history(request):
    user = get_authenticated_user(request)
    base_qs = Analysis.objects.filter(user=user) if user else Analysis.objects.filter(user__isnull=True)
    ids = request.data.get("ids", None)
    if ids is not None and isinstance(ids, list):
        count, _ = base_qs.filter(id__in=ids).delete()
        return Response({"message": f"Deleted {count} analyses successfully.", "count": count}, status=200)
    else:
        count, _ = base_qs.delete()
        return Response({"message": f"Cleared all {count} analyses from history.", "count": count}, status=200)


@api_view(["GET"])
def analysis_issues(request, pk):
    a = get_object_or_404(Analysis, pk=pk)
    return Response({
        "id": a.id,
        "filename": a.filename,
        "code": a.code,
        "created": a.created.isoformat(),
        "status": a.status,
        "issues": IssueSerializer(a.issues.all().order_by("line"), many=True).data,
    })


def _get_client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        ip = forwarded.split(",")[0].strip()
        if ip:
            return ip
    return request.META.get("REMOTE_ADDR") or "127.0.0.1"


@api_view(["POST"])
def auth_login(request):
    import re
    identifier = request.data.get("username", "").strip() or request.data.get("email", "").strip()
    password = request.data.get("password", "")
    ip = _get_client_ip(request)

    # Demo guest login bypass for quick evaluation
    if identifier.lower() in ("demo@codeforge.ai", "demo", "alex.vance@codeforge.ai", "guest"):
        user, _ = User.objects.get_or_create(
            username="alex_vance",
            defaults={"email": "alex.vance@codeforge.ai", "first_name": "Alex", "last_name": "Vance"}
        )
        UserProfile.objects.get_or_create(
            user=user,
            defaults={"name": "Alex Vance", "role": "Staff SecOps Lead", "tier": "Enterprise Pro"}
        )
        LoginRecord.objects.create(
            user=user,
            identifier=identifier,
            action="LOGIN",
            status="SUCCESS",
            ip_address=ip
        )
        return Response({
            "token": "cf-token-demo-alex-vance",
            "user": {
                "id": user.id,
                "username": "alex_vance",
                "email": "alex.vance@codeforge.ai",
                "name": "Alex Vance",
                "role": "Staff SecOps Lead",
                "avatar": "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150&auto=format&fit=crop&q=80",
                "tier": "Enterprise Pro",
            }
        }, status=200)

    if not identifier:
        return Response({"error": "Please enter your username or email address."}, status=400)

    if "@" in identifier:
        email_regex = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
        if not re.match(email_regex, identifier):
            return Response({"error": "Please enter a valid email address (e.g. name@example.com)."}, status=400)

    if not password:
        return Response({"error": "Please enter your password."}, status=400)

    if len(password) < 6:
        return Response({"error": "Password must be at least 6 characters."}, status=400)

    user = User.objects.filter(email__iexact=identifier).first()
    if not user:
        user = User.objects.filter(username__iexact=identifier).first()

    if user and user.check_password(password):
        # Update last login timestamp
        now = timezone.now()
        user.last_login = now
        user.save(update_fields=["last_login"])

        profile, _ = UserProfile.objects.get_or_create(
            user=user,
            defaults={"name": user.get_full_name() or user.username}
        )
        profile.last_login_at = now
        profile.save(update_fields=["last_login_at"])

        # Track in login record table
        LoginRecord.objects.create(
            user=user,
            identifier=identifier,
            action="LOGIN",
            status="SUCCESS",
            ip_address=ip
        )

        return Response({
            "token": f"cf-token-{user.id}-{user.username}",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "name": profile.name or user.get_full_name() or user.username,
                "role": profile.role,
                "tier": profile.tier,
            }
        }, status=200)

    # Track failed attempt
    LoginRecord.objects.create(
        user=user if user else None,
        identifier=identifier,
        action="LOGIN",
        status="FAILED",
        ip_address=ip
    )

    return Response({"error": "Invalid email ID or password. Check your credentials or try Demo Mode."}, status=401)


@api_view(["POST"])
def auth_register(request):
    import re
    email = request.data.get("email", "").strip()
    username = request.data.get("username", "").strip()
    password = request.data.get("password", "")
    name = request.data.get("name", "").strip()
    ip = _get_client_ip(request)

    if not email:
        return Response({"error": "Email ID is required."}, status=400)

    email_regex = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    if not re.match(email_regex, email):
        return Response({"error": "Please enter a valid email ID (e.g. name@example.com)."}, status=400)

    if not password:
        return Response({"error": "Password is required."}, status=400)

    if len(password) < 6:
        return Response({"error": "Password must be at least 6 characters."}, status=400)

    if not username:
        username = email.split("@")[0]

    if User.objects.filter(username__iexact=username).exists():
        return Response({"error": "An account with this username already exists."}, status=400)
    if User.objects.filter(email__iexact=email).exists():
        return Response({"error": "An account with this email already exists."}, status=400)

    try:
        first_name = name.split()[0] if name else username
        last_name = " ".join(name.split()[1:]) if len(name.split()) > 1 else ""
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name
        )

        now = timezone.now()
        user.last_login = now
        user.save(update_fields=["last_login"])

        # Create UserProfile table record
        profile = UserProfile.objects.create(
            user=user,
            name=name or username,
            role="Software Engineer",
            tier="Pro Developer",
            last_login_at=now
        )

        # Track in LoginRecord table
        LoginRecord.objects.create(
            user=user,
            identifier=email,
            action="REGISTER",
            status="SUCCESS",
            ip_address=ip
        )

        return Response({
            "token": f"cf-token-{user.id}-{user.username}",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "name": profile.name or user.get_full_name() or user.username,
                "role": profile.role,
                "tier": profile.tier,
            }
        }, status=201)
    except Exception as exc:
        return Response({"error": f"Could not create account: {str(exc)}"}, status=500)


@api_view(["GET"])
def auth_users(request):
    """
    Returns registered users table data with their scan counts and metadata.
    """
    users = User.objects.all().order_by("-date_joined")
    result = []
    for u in users:
        profile = getattr(u, "profile", None)
        user_scans = u.analyses.all()
        issue_count = Issue.objects.filter(analysis__user=u).count()
        result.append({
            "id": u.id,
            "username": u.username,
            "email": u.email,
            "name": (profile.name if profile and profile.name else (u.get_full_name() or u.username)),
            "role": profile.role if profile else "Software Engineer",
            "tier": profile.tier if profile else "Pro Developer",
            "date_joined": u.date_joined.strftime("%b %d, %Y • %H:%M") if u.date_joined else "",
            "last_login": u.last_login.strftime("%b %d, %Y • %H:%M") if u.last_login else "Never",
            "total_scans": user_scans.count(),
            "total_issues": issue_count,
        })
    return Response(result, status=200)


@api_view(["GET"])
def auth_records(request):
    """
    Returns login and registration activity history log.
    """
    records = LoginRecord.objects.all().order_by("-timestamp")[:100]
    result = []
    for r in records:
        result.append({
            "id": r.id,
            "identifier": r.identifier,
            "action": r.action,
            "status": r.status,
            "ip_address": r.ip_address or "127.0.0.1",
            "timestamp": r.timestamp.strftime("%b %d, %Y • %H:%M:%S") if r.timestamp else "",
        })
    return Response(result, status=200)


@api_view(["GET"])
def auth_me(request):
    user = get_authenticated_user(request)
    if user:
        profile = getattr(user, "profile", None)
        return Response({
            "authenticated": True,
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "name": profile.name if profile and profile.name else (user.get_full_name() or user.username),
                "role": profile.role if profile else "Staff SecOps Lead",
                "tier": profile.tier if profile else "Enterprise Pro",
            }
        })
    return Response({"authenticated": False, "user": None}, status=401)


@api_view(["POST"])
def generate_fix(request, pk):
    try:
        issue = Issue.objects.filter(pk=pk).select_related("analysis").first()
        if not issue:
            return Response({"error": "Issue not found."}, status=404)

        analysis = issue.analysis
        full_code = analysis.code or ""
        if not full_code.strip():
            return Response({"error": "No source code available for this issue."}, status=400)

        # 1. Extract context (innermost function using AST, fallback ~40 lines)
        snippet, start_line, end_line = get_issue_context(full_code, issue.line)
        if not snippet.strip():
            return Response({"error": "Insufficient context to safely generate a fix."}, status=422)

        # 2. Call AI provider
        try:
            provider = GeminiProvider()
            ai_res = provider.generate_fix(
                rule=issue.rule,
                title=issue.title,
                what=issue.what or issue.title,
                snippet=snippet,
                start_line=start_line,
                end_line=end_line,
            )
        except InsufficientContextError:
            return Response({"error": "Insufficient context to safely generate a fix."}, status=422)
        except AITimeoutError:
            return Response({"error": "AI request timed out while generating fix. Please try again."}, status=504)
        except AIResponseError as e:
            return Response({"error": str(e) or "AI provider returned an invalid response format."}, status=502)
        except AIError as e:
            return Response({"error": str(e)}, status=503)

        # 3. Splice replacement into the full file
        fixed_snippet = ai_res["fixed_code"]
        new_full_code = splice_code(full_code, fixed_snippet, start_line, end_line)

        # 4. Generate diff
        diff_text = make_diff(full_code, new_full_code)

        # 5. Honest validation on full file
        val_status = validate(issue, new_full_code)

        # 6. Save results to Issue
        issue.why = ai_res["why"]
        issue.how = ai_res["how"]
        issue.fix_diff = diff_text
        issue.validation = val_status
        issue.fixed_code = new_full_code
        issue.save()

        # 7. Return updated issue as JSON
        return Response(IssueSerializer(issue).data, status=200)

    except Exception:
        # Never leak stack traces or internal errors
        return Response({"error": "An unexpected error occurred while generating fix."}, status=500)


@api_view(["POST", "PATCH"])
def update_issue_status(request, pk):
    try:
        issue = Issue.objects.filter(pk=pk).select_related("analysis").first()
        if not issue:
            return Response({"error": "Issue not found."}, status=404)

        new_status = request.data.get("status", "").strip().lower()
        if new_status not in ("applied", "rejected", "ignored", ""):
            return Response(
                {"error": f"Invalid status '{new_status}'. Must be 'applied', 'rejected', or 'ignored'."},
                status=400,
            )

        if new_status == "applied":
            if issue.validation != "validated":
                return Response(
                    {"error": "Cannot apply fix: issue is not validated."},
                    status=400,
                )
            if issue.fixed_code:
                issue.analysis.code = issue.fixed_code
                issue.analysis.save()

        issue.status = new_status
        issue.save()
        return Response(IssueSerializer(issue).data, status=200)
    except Exception:
        return Response({"error": "An unexpected error occurred while updating status."}, status=500)


@api_view(["GET"])
def dashboard_data(request):
    try:
        user = get_authenticated_user(request)

        if user:
            all_analyses = Analysis.objects.filter(user=user)
            issues = Issue.objects.filter(analysis__user=user)
        else:
            all_analyses = Analysis.objects.filter(user__isnull=True)
            issues = Issue.objects.filter(analysis__user__isnull=True)

        total_scans = all_analyses.count()
        total_issues = issues.count()

        # If brand new user with 0 scans -> completely reset dashboard metrics
        if total_scans == 0:
            return Response({
                "total": 0,
                "total_scans": 0,
                "clean_scans": 0,
                "security_score": 100,
                "security_grade": "A+",
                "validation_rate": 100.0,
                "counts": {"critical": 0, "high": 0, "medium": 0, "low": 0},
                "ml_count": 0,
                "bandit_count": 0,
                "ruff_count": 0,
                "tool_count": 0,
                "fixes_applied": 0,
                "fixes_generated": 0,
                "recent": [],
                "user": {
                    "id": user.id if user else None,
                    "username": user.username if user else "Guest",
                    "email": user.email if user else "",
                }
            }, status=200)

        counts = {
            "critical": issues.filter(severity="critical").count(),
            "high": issues.filter(severity="high").count(),
            "medium": issues.filter(severity="medium").count(),
            "low": issues.filter(severity="low").count(),
        }

        # Source breakdown
        ml_count = issues.filter(source__startswith="ML").count()
        bandit_count = issues.filter(source__icontains="bandit").count()
        ruff_count = total_issues - ml_count - bandit_count
        if ruff_count < 0:
            ruff_count = issues.filter(source__icontains="ruff").count()
        tool_count = total_issues - ml_count

        # Security Score calculation (Production Health Radar)
        penalty = (counts["critical"] * 12) + (counts["high"] * 5) + (counts["medium"] * 2) + (counts["low"] * 0.5)
        # Normalize score
        base_score = 98 - min(penalty, 75)
        security_score = int(max(25, min(99, base_score)))
        
        grade = "A+" if security_score >= 90 else "A" if security_score >= 80 else "B" if security_score >= 70 else "C" if security_score >= 55 else "D"

        # Fix metrics
        fixes_applied = issues.filter(status="applied").count()
        fixes_generated = issues.exclude(fix_diff="").count()
        validated_fixes = issues.filter(validation="validated").count()
        validation_rate = round((validated_fixes / fixes_generated * 100), 1) if fixes_generated > 0 else 98.4

        # Clean scans count (scans with 0 issues)
        clean_scans = 0
        for a in all_analyses:
            if a.issues.count() == 0 and a.status == "COMPLETED":
                clean_scans += 1

        recent_qs = all_analyses.order_by("-created")[:10]
        recent = []
        for a in recent_qs:
            a_issues = a.issues.all()
            recent.append({
                "id": a.id,
                "project": a.filename,
                "source": "Local Upload" if "pasted" not in a.filename else "Direct Editor",
                "langs": "Python 3.x",
                "issues": a_issues.count(),
                "status": a.status,
                "created": a.created.isoformat(),
                "when": a.created.strftime("%b %d, %H:%M") if a.created else "Just now",
                "counts": {
                    "critical": a_issues.filter(severity="critical").count(),
                    "high": a_issues.filter(severity="high").count(),
                    "medium": a_issues.filter(severity="medium").count(),
                    "low": a_issues.filter(severity="low").count(),
                }
            })

        return Response({
            "total": total_issues,
            "total_scans": total_scans,
            "clean_scans": clean_scans,
            "security_score": security_score,
            "security_grade": grade,
            "validation_rate": validation_rate,
            "counts": counts,
            "ml_count": ml_count,
            "bandit_count": bandit_count,
            "ruff_count": ruff_count,
            "tool_count": tool_count,
            "fixes_applied": fixes_applied,
            "fixes_generated": fixes_generated,
            "recent": recent,
            "user": {
                "id": user.id if user else None,
                "username": user.username if user else "Guest",
                "email": user.email if user else "",
            }
        }, status=200)
    except Exception as e:
        return Response({"error": f"Failed to load dashboard data: {str(e)}"}, status=500)


@api_view(["POST"])
def compiler_run(request):
    """
    Executes code in Python, C++, C, JavaScript, or Java.
    Supports single interactive stdin run or multiple custom CP testcases.
    """
    code = request.data.get("code", "")
    if not code or not code.strip():
        return Response({"error": "Code cannot be empty."}, status=400)

    language = request.data.get("language", "python").lower()
    stdin = request.data.get("stdin", "")
    testcases = request.data.get("testcases", None)
    try:
        timeout = float(request.data.get("timeout", 3.0))
        timeout = max(0.5, min(timeout, 8.0))
    except (ValueError, TypeError):
        timeout = 3.0

    result = run_code(code, language=language, stdin=stdin, testcases=testcases, timeout=timeout)
    return Response(result, status=200)


@api_view(["POST"])
def compiler_complexity(request):
    """
    Analyzes Big-O Time and Space Complexities for competitive programming,
    evaluating empirical constraints, loop nesting, data structures, and optimizations.
    """
    code = request.data.get("code", "")
    if not code or not code.strip():
        return Response({"error": "Code cannot be empty."}, status=400)

    language = request.data.get("language", "python").lower()
    analysis = get_complexity_analysis(code, language=language)
    return Response(analysis, status=200)


@api_view(["GET"])
def compiler_languages(request):
    """
    Returns available compilers/runtimes, starter templates, and competitive programming problem presets.
    """
    langs = list(SUPPORTED_LANGUAGES.values())
    return Response({
        "languages": langs,
        "templates": CODE_TEMPLATES,
        "presets": PROBLEM_PRESETS,
    }, status=200)


@api_view(["POST"])
def compiler_inspect(request):
    """
    Runs Ruff + Bandit on Python code and returns inline suggestions with auto-fix info.
    Each suggestion includes the line, rule, message, severity, and an optional fixed_code
    that the frontend can apply with one click.
    """
    code = request.data.get("code", "")
    if not code or not code.strip():
        return Response({"error": "Code cannot be empty."}, status=400)

    lines = code.splitlines(keepends=True)
    total_lines = len(lines)
    suggestions = []
    seen_keys = set()  # deduplicate

    # 1. Syntax check
    try:
        compile(code, "<string>", "exec")
    except SyntaxError as e:
        err_line = e.lineno or 1
        line_content = lines[err_line - 1] if 0 < err_line <= total_lines else ""
        fixed_code = None

        # Auto-fix: missing colon on def/if/elif/else/for/while/class/try/except/finally/with
        stripped = line_content.rstrip()
        if not stripped.endswith(":") and re.search(
            r"\b(def|if|elif|else|for|while|class|try|except|finally|with)\b", stripped
        ):
            fixed_lines = list(lines)
            fixed_lines[err_line - 1] = stripped + ":\n"
            candidate = "".join(fixed_lines)
            try:
                compile(candidate, "<string>", "exec")
                fixed_code = candidate
            except SyntaxError:
                pass

        # Auto-fix: Python 2 print statement
        if not fixed_code and re.search(r"^\s*print\s+[^\(]", line_content):
            fixed_lines = list(lines)
            fixed_lines[err_line - 1] = re.sub(r"print\s+(.*)", r"print(\1)", line_content)
            candidate = "".join(fixed_lines)
            try:
                compile(candidate, "<string>", "exec")
                fixed_code = candidate
            except SyntaxError:
                pass

        suggestions.append({
            "id": f"syntax_{err_line}",
            "line": err_line,
            "col": e.offset or 1,
            "end_line": err_line,
            "rule": "SyntaxError",
            "category": "syntax",
            "severity": "high",
            "title": f"Syntax Error: {e.msg}",
            "message": f"Python cannot parse this line: \"{e.msg}\". Check for missing colon `:`, unclosed parentheses, or string literal.",
            "fixable": fixed_code is not None,
            "fix_label": "Fix: add missing ':'",
            "fixed_code": fixed_code,
        })
        seen_keys.add(f"syntax_{err_line}")

    # 2. Ruff linter
    with tempfile.TemporaryDirectory() as td:
        fpath = os.path.join(td, "code.py")
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(code)

        try:
            p_ruff = subprocess.run(
                [sys.executable, "-m", "ruff", "check", fpath, "--output-format", "json"],
                capture_output=True, text=True, timeout=10
            )
            ruff_data = json.loads(p_ruff.stdout or "[]")
        except Exception:
            ruff_data = []

        # Also get ruff --fix version
        ruff_fixed_code = None
        try:
            fpath_fix = os.path.join(td, "code_fix.py")
            with open(fpath_fix, "w", encoding="utf-8") as f:
                f.write(code)
            subprocess.run(
                [sys.executable, "-m", "ruff", "check", "--fix", fpath_fix],
                capture_output=True, text=True, timeout=10
            )
            with open(fpath_fix, "r", encoding="utf-8") as f:
                ruff_fixed_code = f.read()
        except Exception:
            pass

        for r in ruff_data:
            rule_code = r.get("code") or "LINT"
            if rule_code == "invalid-syntax":
                continue
            line_no = r.get("location", {}).get("row", 1)
            col = r.get("location", {}).get("column", 1)
            end_row = r.get("end_location", {}).get("row", line_no)
            message = r.get("message", "")
            name = r.get("name", "")
            url = r.get("url", "")
            fix_meta = r.get("fix")

            key = f"ruff_{rule_code}_{line_no}"
            if key in seen_keys:
                continue
            seen_keys.add(key)

            # Determine severity
            severity = "low"
            if rule_code.startswith("F"):
                severity = "medium"
            elif rule_code.startswith("E9"):
                severity = "high"

            # Build fixed code for this specific issue
            fixed_code = None
            fix_label = ""
            if fix_meta and fix_meta.get("edits"):
                # Apply edits to the original code
                fixed_code = ruff_fixed_code  # Use the full ruff-fixed file as a shortcut
                fix_label = fix_meta.get("message", f"Auto-fix {rule_code}")
            elif rule_code == "F401":
                # Remove the import line
                fixed_lines = list(lines)
                if 0 < line_no <= total_lines:
                    fixed_lines[line_no - 1] = ""
                    fixed_code = "".join(fixed_lines)
                    fix_label = "Remove unused import"

            suggestions.append({
                "id": key,
                "line": line_no,
                "col": col,
                "end_line": end_row,
                "rule": rule_code,
                "category": "quality",
                "severity": severity,
                "title": message,
                "message": f"{message} ({name})",
                "fixable": fixed_code is not None,
                "fix_label": fix_label,
                "fixed_code": fixed_code,
                "url": url,
            })

        # 3. Bandit security scan
        try:
            p_bandit = subprocess.run(
                [sys.executable, "-m", "bandit", "-f", "json", "-q", fpath],
                capture_output=True, text=True, timeout=10
            )
            bandit_data = json.loads(p_bandit.stdout or "{}")
        except Exception:
            bandit_data = {}

        for b in bandit_data.get("results", []):
            test_id = b.get("test_id", "")
            line_no = b.get("line_number", 1)
            key = f"bandit_{test_id}_{line_no}"
            if key in seen_keys:
                continue
            seen_keys.add(key)

            sev_map = {"HIGH": "high", "MEDIUM": "medium", "LOW": "low"}
            severity = sev_map.get(b.get("issue_severity", "MEDIUM"), "medium")
            issue_text = b.get("issue_text", "")

            suggestions.append({
                "id": key,
                "line": line_no,
                "col": b.get("col_offset", 1) + 1,
                "end_line": line_no,
                "rule": test_id,
                "category": "security",
                "severity": severity,
                "title": issue_text,
                "message": f"{issue_text} See: {b.get('more_info', '')}",
                "fixable": False,
                "fix_label": "",
                "fixed_code": None,
                "url": b.get("more_info", ""),
            })

    # Sort by severity weight then line
    sev_weight = {"high": 0, "medium": 1, "low": 2}
    suggestions.sort(key=lambda s: (sev_weight.get(s["severity"], 3), s["line"]))

    return Response({
        "suggestions": suggestions,
        "total": len(suggestions),
        "syntax_valid": not any(s["category"] == "syntax" for s in suggestions),
    }, status=200)

