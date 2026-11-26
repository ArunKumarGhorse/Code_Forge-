import { useState, useRef } from 'react'
import { motion } from 'framer-motion'
import {
  Hammer,
  ShieldCheck,
  Zap,
  Cpu,
  Lock,
  CheckCircle2,
  ArrowRight,
  Code2,
  Terminal,
  Sun,
  Moon,
  ChevronRight,
  Play,
  Check,
  Copy,
  RotateCcw,
  Binary,
  FileCode,
  Gauge
} from 'lucide-react'

// Realistic vulnerability benchmarks with deterministic rules
const CODE_BENCHMARKS = {
  sqli: {
    id: 'sqli',
    title: 'SQL Injection',
    rule: 'Bandit B608',
    cwe: 'CWE-89',
    sev: 'critical',
    file: 'db/users.py',
    summary: 'Direct string concatenation in SQL statement allows arbitrary query manipulation via user input.',
    vuln: `def query_user_account(username: str):\n    db = get_database_pool()\n    # VULNERABLE: Direct f-string interpolation\n    sql = f"SELECT id, role, hash FROM users WHERE username = '{username}'"\n    return db.execute(sql).fetchone()`,
    fix: `def query_user_account(username: str):\n    db = get_database_pool()\n    # FIXED: Parameterized query prevents injection\n    sql = "SELECT id, role, hash FROM users WHERE username = %s"\n    return db.execute(sql, (username,)).fetchone()`,
    vulnLine: 4,
    fixLine: 4
  },
  subprocess: {
    id: 'subprocess',
    title: 'Command Injection',
    rule: 'Bandit B602',
    cwe: 'CWE-78',
    sev: 'critical',
    file: 'infra/healthcheck.py',
    summary: 'Subprocess execution with shell=True enables shell meta-character evaluation and remote command execution.',
    vuln: `import subprocess\n\ndef ping_host(host_ip: str) -> str:\n    # VULNERABLE: shell=True exposes shell expansion\n    cmd = f"ping -c 1 {host_ip}"\n    return subprocess.check_output(cmd, shell=True, text=True)`,
    fix: `import subprocess\n\ndef ping_host(host_ip: str) -> str:\n    # FIXED: Direct executable call with argument sequence\n    cmd = ["ping", "-c", "1", host_ip]\n    return subprocess.check_output(cmd, shell=False, text=True)`,
    vulnLine: 5,
    fixLine: 5
  },
  secret: {
    id: 'secret',
    title: 'Hardcoded Secret',
    rule: 'Bandit B105',
    cwe: 'CWE-798',
    sev: 'high',
    file: 'services/auth.py',
    summary: 'Plaintext secret stored directly in source code allows credential leaks via version control history.',
    vuln: `# VULNERABLE: Hardcoded API secret in repository\nPAYMENT_SECRET = "sec_live_98a7fbc12e4d567a90b"\nclient = PaymentGateway(secret=PAYMENT_SECRET)`,
    fix: `import os\n\n# FIXED: Sourced securely from runtime environment\nPAYMENT_SECRET = os.environ.get("PAYMENT_SECRET")\nif not PAYMENT_SECRET:\n    raise RuntimeError("PAYMENT_SECRET environment variable unset")\nclient = PaymentGateway(secret=PAYMENT_SECRET)`,
    vulnLine: 2,
    fixLine: 4
  },
  deserial: {
    id: 'deserial',
    title: 'Unsafe Deserialization',
    rule: 'Bandit B301',
    cwe: 'CWE-502',
    sev: 'critical',
    file: 'cache/session.py',
    summary: 'Unpickling untrusted payload can execute arbitrary Python bytecode through __reduce__ magic methods.',
    vuln: `import pickle\n\ndef restore_session(payload: bytes):\n    # VULNERABLE: Unpickling untrusted data\n    return pickle.loads(payload)`,
    fix: `import json\n\ndef restore_session(payload: str):\n    # FIXED: Strict JSON serialization without executable hooks\n    return json.loads(payload)`,
    vulnLine: 5,
    fixLine: 5
  }
}

// Subtle, high-contrast spotlight container with 12px corners and no blurry color soup
function BentoCard({ children, className = '', style = {} }) {
  const cardRef = useRef(null)
  const [coords, setCoords] = useState({ x: 0, y: 0 })
  const [isHovered, setIsHovered] = useState(false)

  const handleMouseMove = (e) => {
    if (!cardRef.current) return
    const rect = cardRef.current.getBoundingClientRect()
    setCoords({ x: e.clientX - rect.left, y: e.clientY - rect.top })
  }

  return (
    <div
      ref={cardRef}
      onMouseMove={handleMouseMove}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      className={`spotlight-card ${className}`}
      style={{
        position: 'relative',
        overflow: 'hidden',
        borderRadius: 12,
        background: 'var(--surface)',
        border: '1px solid var(--border)',
        ...style
      }}
    >
      <div
        style={{
          pointerEvents: 'none',
          position: 'absolute',
          inset: 0,
          opacity: isHovered ? 1 : 0,
          transition: 'opacity 0.25s ease',
          background: `radial-gradient(360px circle at ${coords.x}px ${coords.y}px, var(--accent-soft), transparent 80%)`,
          zIndex: 1,
        }}
      />
      <div style={{ position: 'relative', zIndex: 2, height: '100%' }}>
        {children}
      </div>
    </div>
  )
}

export default function LandingPage({ theme, onToggleTheme, onLaunchApp, onOpenAuth, user }) {
  const [selectedCase, setSelectedCase] = useState('sqli')
  const [isFixed, setIsFixed] = useState(false)
  const [isValidating, setIsValidating] = useState(false)
  const [validationStep, setValidationStep] = useState(0) // 0: idle, 1: compile, 2: ruff, 3: bandit
  const [copied, setCopied] = useState(false)

  const benchmark = CODE_BENCHMARKS[selectedCase]
  const currentCode = isFixed ? benchmark.fix : benchmark.vuln

  const handleRunValidation = () => {
    if (isFixed) {
      setIsFixed(false)
      setValidationStep(0)
      return
    }

    setIsValidating(true)
    setValidationStep(1)

    setTimeout(() => {
      setValidationStep(2)
      setTimeout(() => {
        setValidationStep(3)
        setTimeout(() => {
          setIsFixed(true)
          setIsValidating(false)
        }, 360)
      }, 360)
    }, 360)
  }

  const handleCopyCode = () => {
    navigator.clipboard?.writeText(currentCode)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const codeLines = currentCode.split('\n')

  return (
    <div className="landing-wrap">
      {/* Background technical grid pattern */}
      <div className="tech-grid-bg" />

      {/* Top Navigation - Selective Glass (Subtle border, blur on scroll) */}
      <header className="landing-nav">
        <div className="landing-nav-inner">
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <div
              style={{
                background: 'var(--accent)',
                color: '#ffffff',
                borderRadius: 8,
                padding: '6px 8px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center'
              }}
            >
              <Hammer size={16} strokeWidth={2.2} />
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <span style={{ fontSize: 17, fontWeight: 800, letterSpacing: -0.4 }}>
                Code<span style={{ color: 'var(--accent)' }}>Forge</span>
              </span>
              <span
                style={{
                  fontSize: 11,
                  fontFamily: 'var(--font-mono)',
                  padding: '2px 6px',
                  borderRadius: 4,
                  background: 'var(--surface2)',
                  border: '1px solid var(--border)',
                  color: 'var(--text-muted)'
                }}
              >
                v2.4
              </span>
            </div>
          </div>

          <nav className="landing-links">
            <a href="#interactive-studio">Interactive Studio</a>
            <a href="#pipeline">4-Stage Pipeline</a>
            <a href="#bento-features">Capabilities</a>
          </nav>

          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <button
              className="btn sm ghost"
              onClick={onToggleTheme}
              aria-label="Toggle theme"
              title="Switch light/dark mode"
              style={{ borderRadius: 8, padding: '6px 10px' }}
            >
              {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
            </button>

            {user ? (
              <button
                className="btn sm pri"
                onClick={onLaunchApp}
                style={{ borderRadius: 8, padding: '7px 14px', fontWeight: 600, gap: 6 }}
              >
                Open Studio
                <ArrowRight size={14} />
              </button>
            ) : (
              <>
                <button
                  className="btn sm"
                  onClick={() => onOpenAuth('login')}
                  style={{ borderRadius: 8, padding: '7px 14px', fontWeight: 600 }}
                >
                  Sign In
                </button>
                <button
                  className="btn sm pri"
                  onClick={() => onOpenAuth('signup')}
                  style={{ borderRadius: 8, padding: '7px 14px', fontWeight: 600 }}
                >
                  Get Started
                </button>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="landing-hero">
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
        >
          {/* Single purposeful status pill - No redundant badge soup */}
          <div className="status-pill" style={{ marginBottom: 24 }}>
            <span className="status-dot" />
            <span>Deterministic Static Analysis & Verified AST Auto-Repairs</span>
          </div>

          {/* Crisp typography - Solid accent color instead of purple gradient */}
          <h1 className="hero-title" style={{ maxWidth: 860, margin: '0 auto 20px' }}>
            Static Code Security Meets{' '}
            <span className="hero-accent-text">Verified Auto-Repairs</span>.
          </h1>

          {/* Benefits-First, Specific Copy */}
          <p className="hero-subtitle" style={{ maxWidth: 660, marginBottom: 32 }}>
            CodeForge combines <b>Ruff static analysis</b>, <b>Bandit SAST heuristics</b>, and <b>AST-validated Gemini repairs</b> to diagnose vulnerabilities and guarantee zero-regression patches before git commit.
          </p>

          {/* Two CTAs Max: Primary and Secondary */}
          <div className="hero-cta-group" style={{ marginBottom: 48 }}>
            <button
              className="btn pri hero-cta"
              onClick={onLaunchApp}
              style={{ borderRadius: 8, padding: '12px 24px', fontSize: 14.5, fontWeight: 600, gap: 8 }}
            >
              <Play size={16} fill="currentColor" />
              Launch Security Studio
            </button>
            <button
              className="btn hero-cta"
              onClick={() => {
                const el = document.getElementById('interactive-studio')
                el && el.scrollIntoView({ behavior: 'smooth' })
              }}
              style={{ borderRadius: 8, padding: '12px 24px', fontSize: 14.5, fontWeight: 600, gap: 8 }}
            >
              <Code2 size={16} />
              Interactive Demo
            </button>
          </div>
        </motion.div>

        {/* Real Engineering Key Metrics Strip (Strict 4-Point Spacing, Unified Accent) */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
            gap: 16,
            maxWidth: 880,
            margin: '0 auto 56px',
            textAlign: 'left'
          }}
        >
          <div style={{ background: 'var(--surface)', padding: '16px 20px', borderRadius: 12, border: '1px solid var(--border)' }}>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: 0.6 }}>Static Execution</div>
            <div style={{ fontSize: 22, fontWeight: 800, color: 'var(--accent)', marginTop: 4, letterSpacing: -0.5 }}>&lt; 50ms</div>
            <div style={{ fontSize: 12, color: 'var(--text-dim)', marginTop: 4 }}>Ruff Rust-powered scanner</div>
          </div>
          <div style={{ background: 'var(--surface)', padding: '16px 20px', borderRadius: 12, border: '1px solid var(--border)' }}>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: 0.6 }}>Security Rules</div>
            <div style={{ fontSize: 22, fontWeight: 800, color: 'var(--text)', marginTop: 4, letterSpacing: -0.5 }}>40+ CWEs</div>
            <div style={{ fontSize: 12, color: 'var(--text-dim)', marginTop: 4 }}>Bandit AST rule detection</div>
          </div>
          <div style={{ background: 'var(--surface)', padding: '16px 20px', borderRadius: 12, border: '1px solid var(--border)' }}>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: 0.6 }}>Honest Gate</div>
            <div style={{ fontSize: 22, fontWeight: 800, color: 'var(--accent)', marginTop: 4, letterSpacing: -0.5 }}>3-Step Rescan</div>
            <div style={{ fontSize: 12, color: 'var(--text-dim)', marginTop: 4 }}>AST compile() + 0 regressions</div>
          </div>
          <div style={{ background: 'var(--surface)', padding: '16px 20px', borderRadius: 12, border: '1px solid var(--border)' }}>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: 0.6 }}>CP Arena</div>
            <div style={{ fontSize: 22, fontWeight: 800, color: 'var(--text)', marginTop: 4, letterSpacing: -0.5 }}>5 Runtimes</div>
            <div style={{ fontSize: 12, color: 'var(--text-dim)', marginTop: 4 }}>Python, C++, C, Node, Java</div>
          </div>
        </div>

        {/* Interactive IDE Security Studio Mockup (12px radius, authentic chrome, no blurry glow) */}
        <div id="interactive-studio" className="mockup-window" style={{ maxWidth: 1040, borderRadius: 12 }}>
          {/* Mockup Header with Authentic macOS Chrome and Switcher */}
          <div className="mockup-header" style={{ padding: '12px 20px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
              <div className="window-dots">
                <span className="window-dot" style={{ background: '#ff5f56' }} />
                <span className="window-dot" style={{ background: '#ffbd2e' }} />
                <span className="window-dot" style={{ background: '#27c93f' }} />
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12, color: 'var(--text-muted)' }}>
                <Terminal size={14} />
                <span className="mono">{benchmark.file}</span>
              </div>
            </div>

            {/* Benchmark Switcher Tabs */}
            <div style={{ display: 'flex', gap: 8, overflowX: 'auto', padding: '2px 0' }}>
              {Object.keys(CODE_BENCHMARKS).map((key) => {
                const item = CODE_BENCHMARKS[key]
                const isActive = selectedCase === key
                return (
                  <button
                    key={key}
                    onClick={() => {
                      setSelectedCase(key)
                      setIsFixed(false)
                      setValidationStep(0)
                    }}
                    className={`btn sm ${isActive ? 'pri' : 'ghost'}`}
                    style={{
                      fontSize: 12,
                      padding: '5px 12px',
                      borderRadius: 6,
                      fontWeight: 600,
                      gap: 6
                    }}
                  >
                    <span>{item.title}</span>
                    <span style={{ opacity: 0.75, fontSize: 10.5, fontFamily: 'var(--font-mono)' }}>({item.cwe})</span>
                  </button>
                )
              })}
            </div>
          </div>

          {/* Mockup Body: Split Editor & Inspector */}
          <div className="mockup-body" style={{ minHeight: 340 }}>
            {/* Left Column: Code with line numbers */}
            <div className="mockup-pane left-pane" style={{ padding: '16px 20px', background: 'var(--surface)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12, borderBottom: '1px solid var(--border)', paddingBottom: 10 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <FileCode size={15} style={{ color: isFixed ? 'var(--ok)' : 'var(--accent)' }} />
                  <span style={{ fontWeight: 600, fontSize: 12.5 }}>
                    {isFixed ? 'Patched & Re-compiled Code' : 'Source Code Under Inspection'}
                  </span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <button
                    className="btn ghost sm"
                    onClick={handleCopyCode}
                    style={{ fontSize: 11, padding: '3px 8px', height: 26, gap: 4, borderRadius: 6 }}
                    title="Copy code"
                  >
                    {copied ? <Check size={12} color="var(--ok)" /> : <Copy size={12} />}
                    {copied ? 'Copied' : 'Copy'}
                  </button>
                  <span
                    className="badge"
                    style={{
                      '--c': isFixed ? 'var(--ok)' : benchmark.sev === 'critical' ? 'var(--crit)' : 'var(--high)',
                      fontSize: 10.5,
                      borderRadius: 6
                    }}
                  >
                    {isFixed ? 'VERIFIED SAFE' : `${benchmark.sev.toUpperCase()} · ${benchmark.rule}`}
                  </span>
                </div>
              </div>

              {/* Code lines table with line gutter */}
              <div style={{ display: 'flex', overflowX: 'auto', background: 'var(--surface2)', borderRadius: 8, padding: '12px 8px' }}>
                <div className="code-line-gutter">
                  {codeLines.map((_, idx) => (
                    <div key={idx} style={{ height: 22, lineHeight: '22px' }}>{idx + 1}</div>
                  ))}
                </div>
                <div className="code-line-content" style={{ flex: 1 }}>
                  {codeLines.map((line, idx) => {
                    const lineNum = idx + 1
                    const isTargetLine = !isFixed && lineNum === benchmark.vulnLine
                    const isFixedLine = isFixed && lineNum === benchmark.fixLine
                    return (
                      <div
                        key={idx}
                        style={{
                          height: 22,
                          lineHeight: '22px',
                          backgroundColor: isTargetLine ? 'var(--crit-soft)' : isFixedLine ? 'var(--ok-soft)' : 'transparent',
                          color: isTargetLine ? 'var(--crit)' : isFixedLine ? 'var(--ok)' : 'var(--text)',
                          fontWeight: isTargetLine || isFixedLine ? 600 : 400,
                          borderRadius: 4,
                          padding: '0 6px',
                          display: 'flex',
                          alignItems: 'center'
                        }}
                      >
                        {line}
                      </div>
                    )
                  })}
                </div>
              </div>

              {/* Vulnerability Diagnosis Note */}
              <div
                style={{
                  marginTop: 16,
                  padding: '12px 16px',
                  background: isFixed ? 'var(--ok-soft)' : 'var(--surface2)',
                  borderRadius: 8,
                  borderLeft: `3px solid var(--${isFixed ? 'ok' : benchmark.sev === 'critical' ? 'crit' : 'high'})`,
                  fontSize: 12.5,
                  lineHeight: 1.5
                }}
              >
                {isFixed ? (
                  <span style={{ color: 'var(--text)' }}>
                    <b>Remediation Verified:</b> AST inspection confirmed the target flaw has been eliminated without breaking syntax or introducing secondary issues.
                  </span>
                ) : (
                  <span style={{ color: 'var(--text)' }}>
                    <b>Finding [{benchmark.rule}]:</b> {benchmark.summary}
                  </span>
                )}
              </div>
            </div>

            {/* Right Column: Honest Validation Engine Walkthrough */}
            <div className="mockup-pane right-pane" style={{ padding: '16px 20px', display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12, borderBottom: '1px solid var(--border)', paddingBottom: 10 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <ShieldCheck size={16} color="var(--accent)" />
                    <span style={{ fontWeight: 600, fontSize: 12.5 }}>Honest 3-Step Validator</span>
                  </div>
                  <span className="badge" style={{ '--c': isFixed ? 'var(--ok)' : 'var(--accent)', fontSize: 10.5, borderRadius: 6 }}>
                    {isFixed ? 'VALIDATED' : 'READY TO TEST'}
                  </span>
                </div>

                {/* Diff Preview */}
                <div style={{ fontSize: 11.5, fontWeight: 600, color: 'var(--text-muted)', marginBottom: 8 }}>
                  Synthesized AST Patch Diff:
                </div>
                <div className="diff" style={{ margin: '0 0 16px', fontSize: 12, borderRadius: 8, padding: 10 }}>
                  <div className="d">- {benchmark.vuln.split('\n')[benchmark.vulnLine - 1]}</div>
                  <div className="a">+ {benchmark.fix.split('\n')[benchmark.fixLine - 1]}</div>
                </div>

                {/* 3 Validation Steps */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8, marginBottom: 16 }}>
                  {/* Step 1: compile() */}
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '10px 14px',
                      background: 'var(--surface)',
                      borderRadius: 8,
                      border: '1px solid var(--border)',
                      fontSize: 12.5
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <Binary size={15} color="var(--text-muted)" />
                      <span>Step 1: <code>compile()</code> Syntax Verification</span>
                    </div>
                    {validationStep >= 1 ? (
                      <span style={{ color: 'var(--ok)', display: 'flex', alignItems: 'center', gap: 4, fontSize: 11.5, fontWeight: 600 }}>
                        <Check size={13} strokeWidth={2.5} /> Clean
                      </span>
                    ) : (
                      <span style={{ color: 'var(--text-dim)', fontSize: 11.5 }}>Pending</span>
                    )}
                  </div>

                  {/* Step 2: Ruff rule elimination */}
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '10px 14px',
                      background: 'var(--surface)',
                      borderRadius: 8,
                      border: '1px solid var(--border)',
                      fontSize: 12.5
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <Zap size={15} color="var(--text-muted)" />
                      <span>Step 2: Ruff Linter Rescan</span>
                    </div>
                    {validationStep >= 2 ? (
                      <span style={{ color: 'var(--ok)', display: 'flex', alignItems: 'center', gap: 4, fontSize: 11.5, fontWeight: 600 }}>
                        <Check size={13} strokeWidth={2.5} /> Rule Cleared
                      </span>
                    ) : (
                      <span style={{ color: 'var(--text-dim)', fontSize: 11.5 }}>Pending</span>
                    )}
                  </div>

                  {/* Step 3: Bandit 0-regression check */}
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '10px 14px',
                      background: 'var(--surface)',
                      borderRadius: 8,
                      border: '1px solid var(--border)',
                      fontSize: 12.5
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <ShieldCheck size={15} color="var(--text-muted)" />
                      <span>Step 3: Bandit Regression Test</span>
                    </div>
                    {validationStep >= 3 ? (
                      <span style={{ color: 'var(--ok)', display: 'flex', alignItems: 'center', gap: 4, fontSize: 11.5, fontWeight: 600 }}>
                        <Check size={13} strokeWidth={2.5} /> 0 Regressions
                      </span>
                    ) : (
                      <span style={{ color: 'var(--text-dim)', fontSize: 11.5 }}>Pending</span>
                    )}
                  </div>
                </div>
              </div>

              {/* Action Trigger Button */}
              <button
                className={`btn ${isFixed ? 'ghost' : 'pri'} sm`}
                style={{ width: '100%', padding: '10px 16px', borderRadius: 8, gap: 8, fontWeight: 600 }}
                onClick={handleRunValidation}
                disabled={isValidating}
              >
                {isValidating ? (
                  <>
                    <RotateCcw size={14} className="spin" />
                    Executing Verification Pipeline...
                  </>
                ) : isFixed ? (
                  <>
                    <RotateCcw size={14} />
                    Reset to Vulnerable Snippet
                  </>
                ) : (
                  <>
                    <CheckCircle2 size={15} />
                    Run 3-Step Honest Verification
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* Bento Grid Features Section (Scannable Cards, 12px radius, benefits-first, no emojis) */}
      <section id="bento-features" style={{ maxWidth: 1160, margin: '0 auto 80px', padding: '0 24px' }}>
        <div style={{ textAlign: 'center', maxWidth: 640, margin: '0 auto 40px' }}>
          <h2 style={{ fontSize: 32, fontWeight: 800, letterSpacing: -0.5 }}>
            Engineered for Grounded Developer Confidence
          </h2>
          <p className="sub" style={{ fontSize: 15, marginTop: 8, lineHeight: 1.6 }}>
            No hallucinated fixes. No opaque magic. Every diagnosis is reproducible; every patch is verified by deterministic compilers.
          </p>
        </div>

        <div className="bento-grid">
          {/* Card 1: Tri-Engine Pipeline (Span 8) */}
          <div className="bento-span-8">
            <BentoCard style={{ padding: 28, height: '100%' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
                <div style={{ background: 'var(--accent-soft)', color: 'var(--accent)', padding: 10, borderRadius: 8, display: 'flex' }}>
                  <Zap size={20} />
                </div>
                <div>
                  <h3 style={{ fontSize: 18, fontWeight: 700 }}>Tri-Engine Hybrid Pipeline</h3>
                  <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>Static Linter + SAST Scanner + AST Machine Learning</div>
                </div>
              </div>
              <p className="sub" style={{ fontSize: 14, lineHeight: 1.6, marginBottom: 20 }}>
                Single-tool linters miss semantic context; generative models hallucinate syntax errors. CodeForge orchestrates <b>Ruff</b> for millisecond linting, <b>Bandit</b> for AST vulnerability heuristics, and a <b>Scikit-Learn classifier</b> to evaluate code risk.
              </p>
              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                <span className="badge" style={{ '--c': 'var(--accent)', fontSize: 11.5, borderRadius: 6, display: 'flex', alignItems: 'center', gap: 5 }}>
                  <Zap size={13} /> Ruff (Rust AST)
                </span>
                <span className="badge" style={{ '--c': 'var(--accent)', fontSize: 11.5, borderRadius: 6, display: 'flex', alignItems: 'center', gap: 5 }}>
                  <ShieldCheck size={13} /> Bandit SAST
                </span>
                <span className="badge" style={{ '--c': 'var(--accent)', fontSize: 11.5, borderRadius: 6, display: 'flex', alignItems: 'center', gap: 5 }}>
                  <Cpu size={13} /> Scikit-Learn Model
                </span>
              </div>
            </BentoCard>
          </div>

          {/* Card 2: Honest Validation (Span 4) */}
          <div className="bento-span-4">
            <BentoCard style={{ padding: 28, height: '100%' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
                <div style={{ background: 'var(--accent-soft)', color: 'var(--accent)', padding: 10, borderRadius: 8, display: 'flex' }}>
                  <ShieldCheck size={20} />
                </div>
                <div>
                  <h3 style={{ fontSize: 18, fontWeight: 700 }}>Honest Validation Gate</h3>
                  <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>Zero-Tolerance Gate</div>
                </div>
              </div>
              <p className="sub" style={{ fontSize: 13.5, lineHeight: 1.6, marginBottom: 18 }}>
                A fix is marked <b>Validated</b> only if <code>compile()</code> succeeds, target error count strictly decreases, and zero new warnings appear.
              </p>
              <div style={{ background: 'var(--surface2)', padding: '12px 14px', borderRadius: 8, fontSize: 12.5 }}>
                <div style={{ color: 'var(--ok)', fontWeight: 600, display: 'flex', alignItems: 'center', gap: 6 }}>
                  <Check size={14} strokeWidth={2.5} /> Syntax Verified
                </div>
                <div style={{ color: 'var(--ok)', fontWeight: 600, marginTop: 6, display: 'flex', alignItems: 'center', gap: 6 }}>
                  <Check size={14} strokeWidth={2.5} /> Deterministic Rescan
                </div>
                <div style={{ color: 'var(--text-muted)', marginTop: 6, fontSize: 11.5 }}>Statistical ML flagged as unverified</div>
              </div>
            </BentoCard>
          </div>

          {/* Card 3: Competitive Programming Arena (Span 4) */}
          <div className="bento-span-4">
            <BentoCard style={{ padding: 28, height: '100%' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
                <div style={{ background: 'var(--accent-soft)', color: 'var(--accent)', padding: 10, borderRadius: 8, display: 'flex' }}>
                  <Gauge size={20} />
                </div>
                <div>
                  <h3 style={{ fontSize: 18, fontWeight: 700 }}>CP Arena & Judge</h3>
                  <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>Multi-Language Arena</div>
                </div>
              </div>
              <p className="sub" style={{ fontSize: 13.5, lineHeight: 1.6, marginBottom: 18 }}>
                Run Python 3, C++ (C++17), C (C11), JavaScript, or Java against custom stdin testcases with empirical wall-clock metrics and Big-O Time & Space analysis.
              </p>
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                <span className="badge" style={{ '--c': 'var(--text)', fontSize: 11, borderRadius: 6 }}>Python</span>
                <span className="badge" style={{ '--c': 'var(--text)', fontSize: 11, borderRadius: 6 }}>C++17</span>
                <span className="badge" style={{ '--c': 'var(--text)', fontSize: 11, borderRadius: 6 }}>C11</span>
                <span className="badge" style={{ '--c': 'var(--text)', fontSize: 11, borderRadius: 6 }}>Node.js</span>
                <span className="badge" style={{ '--c': 'var(--text)', fontSize: 11, borderRadius: 6 }}>Java</span>
              </div>
            </BentoCard>
          </div>

          {/* Card 4: Monaco Studio (Span 4) */}
          <div className="bento-span-4">
            <BentoCard style={{ padding: 28, height: '100%' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
                <div style={{ background: 'var(--accent-soft)', color: 'var(--accent)', padding: 10, borderRadius: 8, display: 'flex' }}>
                  <Code2 size={20} />
                </div>
                <div>
                  <h3 style={{ fontSize: 18, fontWeight: 700 }}>Monaco Code Studio</h3>
                  <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>VS Code Fidelity</div>
                </div>
              </div>
              <p className="sub" style={{ fontSize: 13.5, lineHeight: 1.6, marginBottom: 18 }}>
                Full-featured Monaco Editor with inline error squiggles, gutter problem indicators, synchronized click-to-line navigation, and real-time unified diff preview.
              </p>
              <div style={{ background: 'var(--surface2)', padding: '10px 14px', borderRadius: 8, fontSize: 12, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span className="mono">error_markers</span>
                <span style={{ color: 'var(--accent)', fontWeight: 600 }}>Synchronized</span>
              </div>
            </BentoCard>
          </div>

          {/* Card 5: Privacy & Local Sandboxing (Span 4) */}
          <div className="bento-span-4">
            <BentoCard style={{ padding: 28, height: '100%' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
                <div style={{ background: 'var(--accent-soft)', color: 'var(--accent)', padding: 10, borderRadius: 8, display: 'flex' }}>
                  <Lock size={20} />
                </div>
                <div>
                  <h3 style={{ fontSize: 18, fontWeight: 700 }}>Zero-Execution Privacy</h3>
                  <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>Safe Local Boundary</div>
                </div>
              </div>
              <p className="sub" style={{ fontSize: 13.5, lineHeight: 1.6, marginBottom: 18 }}>
                Uploaded code is <b>never executed</b> during security audits. Tools operate exclusively on Abstract Syntax Trees with prompt injection guards on all LLM queries.
              </p>
              <div style={{ background: 'var(--surface2)', padding: '10px 14px', borderRadius: 8, fontSize: 12, color: 'var(--ok)', fontWeight: 600, display: 'flex', alignItems: 'center', gap: 6 }}>
                <Check size={14} strokeWidth={2.5} /> Strict Plaintext AST Delimiters
              </div>
            </BentoCard>
          </div>
        </div>
      </section>

      {/* How It Operates: 4-Stage Architecture Pipeline Section */}
      <section id="pipeline" style={{ background: 'var(--surface2)', padding: '64px 24px', borderTop: '1px solid var(--border)', borderBottom: '1px solid var(--border)' }}>
        <div style={{ maxWidth: 1040, margin: '0 auto', textAlign: 'center' }}>
          <div className="status-pill" style={{ marginBottom: 16, display: 'inline-flex' }}>
            <span className="status-dot" />
            <span>Architecture & Pipeline</span>
          </div>
          <h2 style={{ fontSize: 28, fontWeight: 800, letterSpacing: -0.5 }}>
            From Vulnerable File to Validated Diff in 4 Stages
          </h2>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(230px, 1fr))', gap: 20, marginTop: 40, textAlign: 'left' }}>
            <div style={{ background: 'var(--surface)', padding: 24, borderRadius: 12, border: '1px solid var(--border)' }}>
              <div style={{ fontSize: 11, fontWeight: 700, color: 'var(--accent)', textTransform: 'uppercase', letterSpacing: 0.6 }}>Stage 01</div>
              <h3 style={{ fontSize: 16, fontWeight: 700, margin: '8px 0 8px' }}>Source Parsing</h3>
              <p className="sub" style={{ fontSize: 13, lineHeight: 1.6 }}>
                Python source is parsed into an Abstract Syntax Tree. Syntax validity is confirmed via Python runtime compiler.
              </p>
            </div>

            <div style={{ background: 'var(--surface)', padding: 24, borderRadius: 12, border: '1px solid var(--border)' }}>
              <div style={{ fontSize: 11, fontWeight: 700, color: 'var(--accent)', textTransform: 'uppercase', letterSpacing: 0.6 }}>Stage 02</div>
              <h3 style={{ fontSize: 16, fontWeight: 700, margin: '8px 0 8px' }}>Tri-Engine Audit</h3>
              <p className="sub" style={{ fontSize: 13, lineHeight: 1.6 }}>
                Ruff detects syntax and code smells; Bandit evaluates security traps; Scikit-Learn classifies AST structural risk scores.
              </p>
            </div>

            <div style={{ background: 'var(--surface)', padding: 24, borderRadius: 12, border: '1px solid var(--border)' }}>
              <div style={{ fontSize: 11, fontWeight: 700, color: 'var(--accent)', textTransform: 'uppercase', letterSpacing: 0.6 }}>Stage 03</div>
              <h3 style={{ fontSize: 16, fontWeight: 700, margin: '8px 0 8px' }}>Targeted Synthesis</h3>
              <p className="sub" style={{ fontSize: 13, lineHeight: 1.6 }}>
                Gemini AI synthesizes replacement code constrained specifically to the target AST function context.
              </p>
            </div>

            <div style={{ background: 'var(--surface)', padding: 24, borderRadius: 12, border: '1px solid var(--border)' }}>
              <div style={{ fontSize: 11, fontWeight: 700, color: 'var(--ok)', textTransform: 'uppercase', letterSpacing: 0.6 }}>Stage 04</div>
              <h3 style={{ fontSize: 16, fontWeight: 700, margin: '8px 0 8px' }}>Honest Rescan</h3>
              <p className="sub" style={{ fontSize: 13, lineHeight: 1.6 }}>
                Patched AST is re-tested against compile(), Ruff, and Bandit. Only passing diffs receive the Validated badge.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Bottom CTA Banner (Max Two CTAs) */}
      <section style={{ maxWidth: 960, margin: '80px auto', padding: '0 24px', textAlign: 'center' }}>
        <BentoCard style={{ padding: '48px 32px', textAlign: 'center' }}>
          <h2 style={{ fontSize: 30, fontWeight: 800, marginBottom: 12, letterSpacing: -0.5 }}>
            Start Auditing & Repairing Python Code
          </h2>
          <p className="sub" style={{ maxWidth: 540, margin: '0 auto 28px', fontSize: 15, lineHeight: 1.6 }}>
            Run deterministic static analysis, test competitive programming solutions, and apply verified AI diffs in seconds.
          </p>
          <div style={{ display: 'flex', justifyContent: 'center', gap: 14, flexWrap: 'wrap' }}>
            <button
              className="btn pri hero-cta"
              onClick={onLaunchApp}
              style={{ borderRadius: 8, padding: '12px 24px', fontSize: 14.5, fontWeight: 600, gap: 8 }}
            >
              Launch CodeForge Studio
              <ArrowRight size={16} />
            </button>
            {!user && (
              <button
                className="btn hero-cta"
                onClick={() => onOpenAuth('signup')}
                style={{ borderRadius: 8, padding: '12px 24px', fontSize: 14.5, fontWeight: 600 }}
              >
                Create Free Account
              </button>
            )}
          </div>
        </BentoCard>
      </section>

      {/* Footer (Clean, professional, high-contrast) */}
      <footer style={{ borderTop: '1px solid var(--border)', padding: '32px 24px', textAlign: 'center', fontSize: 13, color: 'var(--text-muted)' }}>
        <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 8, marginBottom: 8 }}>
          <Hammer size={15} color="var(--accent)" />
          <span style={{ fontWeight: 700, color: 'var(--text)' }}>CodeForge</span>
          <span>· Deterministic Static Analysis & AST-Validated Security</span>
        </div>
        <p>© 2026 CodeForge. Built with Ruff, Bandit, Scikit-Learn & Gemini.</p>
      </footer>
    </div>
  )
}
