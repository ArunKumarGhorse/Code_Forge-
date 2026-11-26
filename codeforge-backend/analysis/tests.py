import json
from unittest.mock import patch, MagicMock
from django.test import TestCase
from rest_framework.test import APIClient

from .fixes import make_diff, validate, get_issue_context, splice_code
from .ml import ml_findings
from .models import Analysis, Issue


class CodeForgePipelineTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_make_diff(self):
        """Verifies make_diff generates unified diff lines starting with + and -."""
        old = "def hello():\n    print('old')\n"
        new = "def hello():\n    print('new')\n"
        diff = make_diff(old, new)
        self.assertIn("-    print('old')", diff)
        self.assertIn("+    print('new')", diff)
        self.assertNotIn("+++", diff)
        self.assertNotIn("---", diff)

    def test_get_issue_context_and_splice(self):
        """Verifies AST extracts the enclosing function and splice_code cleanly replaces it."""
        code = (
            "import os\n\n"
            "def target_func(x):\n"
            "    return x + 1\n\n"
            "def other_func():\n"
            "    pass\n"
        )
        snippet, start, end = get_issue_context(code, target_line=4)
        self.assertIn("def target_func(x):", snippet)
        self.assertEqual(start, 3)
        self.assertEqual(end, 4)

        replacement = "def target_func(x):\n    return x + 2\n"
        spliced = splice_code(code, replacement, start, end)
        self.assertIn("return x + 2", spliced)
        self.assertIn("def other_func():", spliced)

    def test_validate_passes_when_target_rule_count_drops(self):
        """Valid fix passes syntax, drops target rule count, and introduces no new issues."""
        code_with_unused = "import sys\nimport os\nprint(os.getcwd())\n"
        analysis = Analysis.objects.create(code=code_with_unused, filename="sample.py")
        issue = Issue.objects.create(
            analysis=analysis,
            title="Unused import sys",
            severity="low",
            confidence=0.99,
            line=1,
            rule="F401",
            source="Ruff",
        )
        fixed_code = "import os\nprint(os.getcwd())\n"
        result = validate(issue, fixed_code)
        self.assertEqual(result, "validated")

    def test_validate_fails_on_syntax_error(self):
        """Fix with invalid Python syntax must evaluate to 'failed'."""
        analysis = Analysis.objects.create(code="print('hello')", filename="sample.py")
        issue = Issue.objects.create(
            analysis=analysis,
            title="Syntax issue",
            severity="high",
            confidence=0.9,
            line=1,
            rule="F401",
            source="Ruff",
        )
        broken_code = "def broken(\n"
        result = validate(issue, broken_code)
        self.assertEqual(result, "failed")

    def test_validate_fails_when_target_rule_not_dropped(self):
        """If the target rule remains in the new code, validation must fail."""
        code_with_unused = "import sys\nimport os\nprint(os.getcwd())\n"
        analysis = Analysis.objects.create(code=code_with_unused, filename="sample.py")
        issue = Issue.objects.create(
            analysis=analysis,
            title="Unused import sys",
            severity="low",
            confidence=0.99,
            line=1,
            rule="F401",
            source="Ruff",
        )
        # sys is still unused here
        not_fixed_code = "import sys\nimport os\nprint(os.name)\n"
        result = validate(issue, not_fixed_code)
        self.assertEqual(result, "failed")

    def test_validate_ml_issue_always_incomplete(self):
        """Per Rule 4, ML issues can never be validated and must return 'incomplete'."""
        analysis = Analysis.objects.create(code="def risky(): pass", filename="sample.py")
        ml_issue = Issue.objects.create(
            analysis=analysis,
            title="Risky function",
            severity="medium",
            confidence=0.75,
            line=1,
            rule="ML-VULN",
            source="ML model (unverified)",
        )
        result = validate(ml_issue, "def risky(): pass\n")
        self.assertEqual(result, "incomplete")

    def test_ml_findings_on_sample_code(self):
        """Verifies that the ML model scores functions without crashing."""
        sample_code = (
            "def safe_calc(a, b):\n"
            "    return a + b\n\n"
            "def risky_run(cmd):\n"
            "    import os\n"
            "    return os.system(cmd)\n"
        )
        findings = list(ml_findings(sample_code))
        self.assertIsInstance(findings, list)
        for name, start, score in findings:
            self.assertIsInstance(name, str)
            self.assertIsInstance(start, int)
            self.assertIsInstance(score, float)
            self.assertGreaterEqual(score, 0.0)
            self.assertLessEqual(score, 1.0)

    def test_create_analysis_empty_code_returns_400(self):
        """Submitting empty code to /api/analyses/ returns 400 Bad Request."""
        res = self.client.post("/api/analyses/", {"code": "   "}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json(), {"error": "Code is empty"})

    @patch("analysis.views.GeminiProvider")
    def test_generate_fix_with_mocked_ai(self, mock_gemini_cls):
        """Tests generate_fix endpoint with mocked AI provider (no real network calls)."""
        instance = mock_gemini_cls.return_value
        instance.generate_fix.return_value = {
            "why": "Unused imports add noise to code.",
            "how": "Remove unused import.",
            "fixed_code": "import os\nprint(os.getcwd())",
        }

        analysis = Analysis.objects.create(
            code="import sys\nimport os\nprint(os.getcwd())\n",
            filename="sample.py",
        )
        issue = Issue.objects.create(
            analysis=analysis,
            title="`sys` imported but unused",
            severity="low",
            confidence=0.99,
            line=1,
            rule="F401",
            source="Ruff",
        )

        res = self.client.post(f"/api/issues/{issue.id}/generate-fix/")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["id"], issue.id)
        self.assertEqual(data["validation"], "validated")
        self.assertIn("-import sys", data["fix_diff"])
        self.assertEqual(data["why"], "Unused imports add noise to code.")

    def test_compiler_languages_endpoint(self):
        """Verifies GET /api/compiler/languages/ returns supported languages and presets."""
        res = self.client.get("/api/compiler/languages/")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("languages", data)
        self.assertIn("templates", data)
        self.assertIn("presets", data)
        lang_ids = [l["id"] for l in data["languages"]]
        self.assertIn("python", lang_ids)
        self.assertIn("cpp", lang_ids)

    def test_compiler_run_python_single(self):
        """Tests POST /api/compiler/run/ with single input string."""
        code = "import sys\nname = sys.stdin.read().strip()\nprint(f'Hello {name}!')\n"
        res = self.client.post("/api/compiler/run/", {
            "code": code,
            "language": "python",
            "stdin": "CodeForge"
        }, format="json")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "SUCCESS")
        self.assertIn("Hello CodeForge!", data["stdout"])
        self.assertGreaterEqual(data["time_ms"], 0.0)

    def test_compiler_run_python_testcases(self):
        """Tests batch custom testcases judging with Accepted and Wrong Answer."""
        code = "import sys\nt = int(sys.stdin.readline())\nprint(t * 2)\n"
        testcases = [
            {"id": 1, "input": "5", "expected_output": "10"},
            {"id": 2, "input": "12", "expected_output": "24"},
            {"id": 3, "input": "3", "expected_output": "99"}, # Intentional wrong expected
        ]
        res = self.client.post("/api/compiler/run/", {
            "code": code,
            "language": "python",
            "testcases": testcases
        }, format="json")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["verdict"], "Wrong Answer")
        self.assertEqual(data["total_tests"], 3)
        self.assertEqual(data["passed_tests"], 2)
        self.assertEqual(data["failed_tests"], 1)

    def test_compiler_run_tle(self):
        """Tests infinite loop triggering Time Limit Exceeded."""
        code = "while True: pass\n"
        res = self.client.post("/api/compiler/run/", {
            "code": code,
            "language": "python",
            "timeout": 0.5
        }, format="json")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "TLE")

    def test_compiler_complexity_analysis(self):
        """Tests POST /api/compiler/complexity/ static complexity estimation."""
        code_linear = (
            "def solve(nums, target):\n"
            "    seen = {}\n"
            "    for i, x in enumerate(nums):\n"
            "        if target - x in seen:\n"
            "            return [seen[target - x], i]\n"
            "        seen[x] = i\n"
            "    return []\n"
        )
        res = self.client.post("/api/compiler/complexity/", {
            "code": code_linear,
            "language": "python"
        }, format="json")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["time_complexity"], "O(N)")
        self.assertEqual(data["space_complexity"], "O(N)")
        self.assertIn("competitive_verdict", data)

    def test_chatbot_validation(self):
        """Tests POST /api/chatbot/ input validation."""
        res = self.client.post("/api/chatbot/", {}, format="json")
        self.assertEqual(res.status_code, 400)

        res2 = self.client.post("/api/chatbot/", {"messages": [{"role": "user", "content": ""}]}, format="json")
        self.assertEqual(res2.status_code, 400)

    @patch("urllib.request.urlopen")
    def test_chatbot_mocked_success(self, mock_urlopen):
        """Tests POST /api/chatbot/ with mocked Gemini response."""
        import io
        fake_gemini_resp = json.dumps({
            "candidates": [{
                "content": {
                    "parts": [{"text": "SQL injection can be prevented using parameterized queries."}]
                }
            }]
        }).encode("utf-8")

        mock_cm = MagicMock()
        mock_cm.__enter__.return_value = io.BytesIO(fake_gemini_resp)
        mock_urlopen.return_value = mock_cm

        with patch.dict("os.environ", {"GEMINI_API_KEY": "fake_test_key"}):
            res = self.client.post("/api/chatbot/", {
                "messages": [{"role": "user", "content": "How to prevent SQL injection?"}]
            }, format="json")

        self.assertEqual(res.status_code, 200)
        self.assertIn("parameterized queries", res.json()["reply"])

    def test_user_registration_and_login_tables(self):
        """Tests that registration and login properly record into UserProfile and LoginRecord tables."""
        from analysis.models import UserProfile, LoginRecord

        # 1. Register a new user
        reg_payload = {
            "email": "testuser@example.com",
            "username": "testuser",
            "name": "Test User",
            "password": "ValidPassword123!"
        }
        res_reg = self.client.post("/api/auth/register/", reg_payload, format="json")
        self.assertEqual(res_reg.status_code, 201)
        reg_data = res_reg.json()
        self.assertIn("token", reg_data)

        # Verify UserProfile was created
        profile = UserProfile.objects.filter(user__username="testuser").first()
        self.assertIsNotNone(profile)
        self.assertEqual(profile.name, "Test User")

        # Verify LoginRecord table has REGISTER event
        reg_record = LoginRecord.objects.filter(identifier="testuser@example.com", action="REGISTER").first()
        self.assertIsNotNone(reg_record)
        self.assertEqual(reg_record.status, "SUCCESS")

        # 2. Login as the newly created user
        login_payload = {
            "email": "testuser@example.com",
            "password": "ValidPassword123!"
        }
        res_login = self.client.post("/api/auth/login/", login_payload, format="json")
        self.assertEqual(res_login.status_code, 200)
        token = res_login.json()["token"]

        # Verify LoginRecord table has LOGIN event
        login_record = LoginRecord.objects.filter(identifier="testuser@example.com", action="LOGIN").first()
        self.assertIsNotNone(login_record)
        self.assertEqual(login_record.status, "SUCCESS")

        # 3. Check registered users table endpoint
        res_users = self.client.get("/api/auth/users/")
        self.assertEqual(res_users.status_code, 200)
        users_list = res_users.json()
        usernames = [u["username"] for u in users_list]
        self.assertIn("testuser", usernames)

        # 4. Check login records table endpoint
        res_records = self.client.get("/api/auth/records/")
        self.assertEqual(res_records.status_code, 200)
        self.assertTrue(len(res_records.json()) >= 2)

    @patch("threading.Thread")
    def test_new_user_dashboard_reset_and_user_scoped_scans(self, mock_thread):
        """Tests that a brand new user starts with 0 scans / reset dashboard, and analyses are user-scoped."""
        # Mock thread to run synchronously or skip background analysis
        mock_thread.return_value.start.side_effect = lambda: None
        # 1. Register new user
        reg_payload = {
            "email": "freshuser@example.com",
            "username": "freshuser",
            "name": "Fresh User",
            "password": "PasswordStrong999!"
        }
        res = self.client.post("/api/auth/register/", reg_payload, format="json")
        token = res.json()["token"]

        # 2. Query dashboard with new user's auth token
        dash_res = self.client.get("/api/dashboard/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(dash_res.status_code, 200)
        dash_data = dash_res.json()

        # Stats must be completely reset for this new user!
        self.assertEqual(dash_data["total_scans"], 0)
        self.assertEqual(dash_data["total"], 0)
        self.assertEqual(dash_data["security_score"], 100)
        self.assertEqual(dash_data["security_grade"], "A+")
        self.assertEqual(len(dash_data["recent"]), 0)

        # 3. User creates an analysis
        code = "def add(a, b):\n    return a + b\n"
        create_res = self.client.post(
            "/api/analyses/",
            {"filename": "math_helper.py", "code": code},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}"
        )
        self.assertEqual(create_res.status_code, 201)
        analysis_id = create_res.json()["id"]

        # 4. Query dashboard again — now user has 1 scan!
        dash_res_after = self.client.get("/api/dashboard/", HTTP_AUTHORIZATION=f"Bearer {token}")
        dash_data_after = dash_res_after.json()
        self.assertEqual(dash_data_after["total_scans"], 1)
        self.assertEqual(len(dash_data_after["recent"]), 1)
        self.assertEqual(dash_data_after["recent"][0]["id"], analysis_id)

        # 5. Verify GET /api/analyses/ also returns only this user's scans
        history_res = self.client.get("/api/analyses/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(history_res.status_code, 200)
        self.assertEqual(len(history_res.json()), 1)
        self.assertEqual(history_res.json()[0]["id"], analysis_id)

    def test_generate_fix_fallback_sql_injection_and_secret(self):
        """When GEMINI_API_KEY is missing/placeholder, local fixer generates validated fixes."""
        sql_code = (
            "import sqlite3\n\n"
            "def find_user(username):\n"
            "    conn = sqlite3.connect('app.db')\n"
            "    query = \"SELECT id FROM users WHERE name = '\" + username + \"'\"\n"
            "    cur = conn.cursor()\n"
            "    cur.execute(query)\n"
            "    return cur.fetchone()\n"
        )
        analysis = Analysis.objects.create(code=sql_code, filename="auth.py")
        issue_sql = Issue.objects.create(
            analysis=analysis,
            title="Possible SQL injection vector through string-based query construction.",
            severity="medium",
            confidence=0.7,
            line=5,
            rule="B608",
            source="Bandit",
        )
        with patch.dict("os.environ", {"GEMINI_API_KEY": "your_gemini_api_key_here"}):
            res = self.client.post(f"/api/issues/{issue_sql.id}/generate-fix/")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["validation"], "validated")
        self.assertIn("?", data["fixed_code"])
        self.assertIn("(username,)", data["fixed_code"])

    def test_generate_fix_fallback_syntax_typo_and_ml(self):
        """Local fixer handles syntax errors, F821 typos, and ML-VULN explanations cleanly."""
        typo_code = "prin('hello')\n"
        a_typo = Analysis.objects.create(code=typo_code, filename="typo.py")
        i_typo = Issue.objects.create(
            analysis=a_typo,
            title="Undefined name `prin`",
            severity="low",
            confidence=0.99,
            line=1,
            rule="F821",
            source="Ruff",
        )
        with patch.dict("os.environ", {"GEMINI_API_KEY": ""}):
            res_typo = self.client.post(f"/api/issues/{i_typo.id}/generate-fix/")
        self.assertEqual(res_typo.status_code, 200)
        self.assertEqual(res_typo.json()["validation"], "validated")
        self.assertEqual(res_typo.json()["fixed_code"].strip(), "print('hello')")

        syn_code = "def greet(name)\n    return f'hi {name}'\n"
        a_syn = Analysis.objects.create(code=syn_code, filename="syn.py")
        i_syn = Issue.objects.create(
            analysis=a_syn,
            title="Expected `:`, found newline",
            severity="high",
            confidence=0.99,
            line=1,
            rule="SYNTAX",
            source="Ruff",
        )
        with patch.dict("os.environ", {"GEMINI_API_KEY": "your_gemini_api_key_here"}):
            res_syn = self.client.post(f"/api/issues/{i_syn.id}/generate-fix/")
        self.assertEqual(res_syn.status_code, 200)
        self.assertEqual(res_syn.json()["validation"], "validated")
        self.assertIn("def greet(name):", res_syn.json()["fixed_code"])

        ml_code = "def risky(cmd):\n    import os\n    return os.system(cmd)\n"
        a_ml = Analysis.objects.create(code=ml_code, filename="ml.py")
        i_ml = Issue.objects.create(
            analysis=a_ml,
            title="Function 'risky' looks risky (ML prediction)",
            severity="medium",
            confidence=0.81,
            line=1,
            rule="ML-VULN",
            source="ML model (unverified)",
        )
        with patch.dict("os.environ", {"GEMINI_API_KEY": ""}):
            res_ml = self.client.post(f"/api/issues/{i_ml.id}/generate-fix/")
        self.assertEqual(res_ml.status_code, 200)
        self.assertEqual(res_ml.json()["validation"], "incomplete")
        self.assertTrue(len(res_ml.json()["why"]) > 10)
        self.assertTrue(len(res_ml.json()["how"]) > 10)

    def test_chatbot_fallback_without_api_key(self):
        """Chatbot falls back to local analyzer mode and reviews active code without 503 errors."""
        with patch.dict("os.environ", {"GEMINI_API_KEY": "your_gemini_api_key_here"}):
            res_topic = self.client.post("/api/chatbot/", {
                "messages": [{"role": "user", "content": "Explain SQL injection risks"}],
            }, format="json")
            self.assertEqual(res_topic.status_code, 200)
            self.assertEqual(res_topic.json()["provider"], "local")
            self.assertIn("B608", res_topic.json()["reply"])

            res_review = self.client.post("/api/chatbot/", {
                "messages": [{"role": "user", "content": "Please review my active code for errors"}],
                "code": "import os\nprin('hello')\n",
            }, format="json")
            self.assertEqual(res_review.status_code, 200)
            reply = res_review.json()["reply"]
            self.assertIn("F821", reply)
            self.assertIn("print('hello')", reply)

    @patch("threading.Thread")
    def test_strict_auth_and_individual_user_isolation(self, mock_thread):
        """Strict email+password DB auth, signed tokens, and isolated per-user work."""
        from django.contrib.auth.models import User
        mock_thread.return_value.start.side_effect = lambda: None

        # 1. Weak password rejected on registration
        bad_reg = self.client.post("/api/auth/register/", {
            "email": "weak@example.com",
            "username": "weakuser",
            "name": "Weak User",
            "password": "password123",  # missing uppercase & special char
        }, format="json")
        self.assertEqual(bad_reg.status_code, 400)

        # 2. Demo passwordless bypass must be rejected (strict DB auth)
        demo_res = self.client.post("/api/auth/login/", {
            "email": "demo@codeforge.ai",
            "password": "AnyWrongPassword1!",
        }, format="json")
        self.assertEqual(demo_res.status_code, 401)

        # 3. Register User A and User B with strict credentials
        res_a = self.client.post("/api/auth/register/", {
            "email": "alice@example.com",
            "username": "alice",
            "name": "Alice",
            "password": "AliceStrong99!",
        }, format="json")
        self.assertEqual(res_a.status_code, 201)
        token_a = res_a.json()["token"]
        self.assertTrue(token_a.startswith("cf-sig-"))

        # Verify password is stored hashed in DB and validates
        user_a = User.objects.get(email="alice@example.com")
        self.assertNotEqual(user_a.password, "AliceStrong99!")
        self.assertTrue(user_a.check_password("AliceStrong99!"))

        # Wrong password login rejected
        wrong_login = self.client.post("/api/auth/login/", {
            "email": "alice@example.com",
            "password": "WrongPassword99!",
        }, format="json")
        self.assertEqual(wrong_login.status_code, 401)

        res_b = self.client.post("/api/auth/register/", {
            "email": "bob@example.com",
            "username": "bob",
            "name": "Bob",
            "password": "BobStrong99!",
        }, format="json")
        self.assertEqual(res_b.status_code, 201)
        token_b = res_b.json()["token"]

        # 4. Tampered token rejected with 401
        bad_tok = self.client.get("/api/dashboard/", HTTP_AUTHORIZATION="Bearer cf-sig-tampered")
        self.assertEqual(bad_tok.status_code, 401)

        # 5. Alice creates an analysis; Bob cannot view or delete Alice's work
        a_create = self.client.post(
            "/api/analyses/",
            {"filename": "alice_secret.py", "code": "x = 1\n"},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token_a}",
        )
        self.assertEqual(a_create.status_code, 201)
        alice_analysis_id = a_create.json()["id"]

        # Bob blocked from Alice's analysis & issues
        self.assertEqual(
            self.client.get(f"/api/analyses/{alice_analysis_id}/", HTTP_AUTHORIZATION=f"Bearer {token_b}").status_code,
            403,
        )
        self.assertEqual(
            self.client.get(f"/api/analyses/{alice_analysis_id}/issues/", HTTP_AUTHORIZATION=f"Bearer {token_b}").status_code,
            403,
        )
        self.assertEqual(
            self.client.delete(f"/api/analyses/{alice_analysis_id}/", HTTP_AUTHORIZATION=f"Bearer {token_b}").status_code,
            403,
        )
        # Unauthenticated caller also blocked
        self.assertEqual(self.client.get(f"/api/analyses/{alice_analysis_id}/issues/").status_code, 403)

        # Bob's dashboard, history, profile & login records are strictly isolated
        bob_dash = self.client.get("/api/dashboard/", HTTP_AUTHORIZATION=f"Bearer {token_b}").json()
        self.assertEqual(bob_dash["total_scans"], 0)
        bob_hist = self.client.get("/api/analyses/", HTTP_AUTHORIZATION=f"Bearer {token_b}").json()
        self.assertEqual(len(bob_hist), 0)
        bob_users = self.client.get("/api/auth/users/", HTTP_AUTHORIZATION=f"Bearer {token_b}").json()
        self.assertEqual([u["email"] for u in bob_users], ["bob@example.com"])
        bob_records = self.client.get("/api/auth/records/", HTTP_AUTHORIZATION=f"Bearer {token_b}").json()
        self.assertTrue(all(r["identifier"] == "bob@example.com" for r in bob_records))

    def test_production_cors_preflight_and_proxy_forwarded_ip(self):
        """CORS preflight and multi-IP X-Forwarded-For headers work cleanly in production."""
        from analysis.models import LoginRecord

        preflight = self.client.options(
            "/api/auth/login/",
            HTTP_ORIGIN="https://codeforge.vercel.app",
        )
        self.assertEqual(preflight.status_code, 200)
        self.assertEqual(preflight["Access-Control-Allow-Origin"], "https://codeforge.vercel.app")
        self.assertIn("Authorization", preflight["Access-Control-Allow-Headers"])

        reg = self.client.post(
            "/api/auth/register/",
            {
                "email": "proxyuser@example.com",
                "username": "proxyuser",
                "name": "Proxy User",
                "password": "ProxyStrong99!",
            },
            format="json",
            HTTP_ORIGIN="https://codeforge.vercel.app",
            HTTP_X_FORWARDED_FOR="203.0.113.42, 10.0.0.5",
            REMOTE_ADDR="",
        )
        self.assertEqual(reg.status_code, 201)
        self.assertEqual(reg["Access-Control-Allow-Origin"], "https://codeforge.vercel.app")
        rec = LoginRecord.objects.filter(identifier="proxyuser@example.com").first()
        self.assertIsNotNone(rec)
        self.assertEqual(rec.ip_address, "203.0.113.42")






