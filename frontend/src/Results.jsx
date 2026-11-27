import { useEffect, useMemo, useRef, useState } from 'react'
import Editor from '@monaco-editor/react'
import {
  Search,
  Wand2,
  Check,
  X,
  EyeOff,
  Cpu,
  Wrench,
  FileCode2,
  Loader2,
  Gauge,
  ShieldAlert,
  AlertCircle,
  HelpCircle,
  CheckCircle2,
  Sparkles,
  ArrowRight,
  ExternalLink,
  ChevronRight,
  ShieldCheck
} from 'lucide-react'
import { ORDER, SEV } from './data'

const MARK = { critical: 8, high: 8, medium: 4, low: 2 } // Monaco: 8 error, 4 warning, 2 info
const VAL = {
  validated: ['AST Validated Safe', 'ok', ShieldCheck],
  failed: ['Validation Failed', 'crit', X],
  incomplete: ['Validation Incomplete (Statistical ML)', 'med', HelpCircle]
}

function ConfidenceMeter({ confidence, source }) {
  const pct = Math.round((confidence || 0) * 100)
  const isML = source?.toLowerCase().includes('ml')

  let color = 'var(--ok)'
  let label = 'Very High'
  let description = `Deterministic static detection via ${source}`

  if (isML) {
    color = 'var(--purple)'
    label = 'Statistical Risk'
    description = 'Evaluated by Scikit-Learn AST Random Forest model based on structural code features'
  } else if (pct >= 90) {
    color = 'var(--ok)'
    label = 'Deterministic (High)'
  } else if (pct >= 75) {
    color = 'var(--cyan)'
    label = 'High Confidence'
  } else if (pct >= 50) {
    color = 'var(--med)'
    label = 'Moderate Confidence'
  } else {
    color = 'var(--text-muted)'
    label = 'Low Confidence'
  }

  return (
    <div className="confidence-meter-container">
      <div className="confidence-meter-header">
        <span className="confidence-meter-title">
          <Gauge size={14} style={{ color }} />
          <span>Confidence Score</span>
        </span>
        <span className="confidence-meter-value" style={{ color }}>
          {pct}% <span className="confidence-meter-level">({label})</span>
        </span>
      </div>
      <div className="confidence-meter-track">
        <div
          className="confidence-meter-fill"
          style={{
            width: `${Math.max(pct, 5)}%`,
            backgroundColor: color,
            boxShadow: `0 0 10px ${color}40`
          }}
        />
      </div>
      <div className="confidence-meter-caption">
        {description}
      </div>
    </div>
  )
}

export default function Results({ theme, analysisId }) {
  const [data, setData] = useState(null)
  const [sel, setSel] = useState(null)
  const [sev, setSev] = useState('all')
  const [q, setQ] = useState('')
  const [status, setStatus] = useState({})
  const [error, setError] = useState('')
  const [generating, setGenerating] = useState(false)
  const [genError, setGenError] = useState('')
  const ed = useRef(null)
  const deco = useRef(null)

  useEffect(() => {
    if (!analysisId) return
    fetch(`/api/analyses/${analysisId}/issues/`)
      .then(r => {
        if (!r.ok) throw new Error()
        return r.json()
      })
      .then(d => {
        setData(d)
        setSel(d.issues[0] || null)
        const initStatus = {}
        d.issues.forEach(i => {
          if (i.status) initStatus[i.id] = i.status
        })
        setStatus(initStatus)
      })
      .catch(() => setError('Could not load results. Is the Django server running?'))
  }, [analysisId])

  const generateFix = async () => {
    if (!sel || generating) return
    setGenerating(true)
    setGenError('')
    try {
      const res = await fetch(`/api/issues/${sel.id}/generate-fix/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
      })
      const updated = await res.json()
      if (!res.ok) {
        throw new Error(updated.error || 'Failed to generate fix.')
      }
      setData(d => ({
        ...d,
        issues: d.issues.map(i => (i.id === updated.id ? updated : i)),
      }))
      setSel(updated)
    } catch (err) {
      setGenError(err.message || 'Error generating fix.')
    } finally {
      setGenerating(false)
    }
  }

  const mark = async v => {
    if (!sel) return
    try {
      const res = await fetch(`/api/issues/${sel.id}/status/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: v }),
      })
      const updated = await res.json()
      if (!res.ok) {
        throw new Error(updated.error || 'Failed to update status.')
      }
      setStatus(s => ({ ...s, [sel.id]: v }))
      setData(d => ({
        ...d,
        code: v === 'applied' && updated.fixed_code ? updated.fixed_code : d.code,
        issues: d.issues.map(i => (i.id === updated.id ? { ...i, status: v } : i)),
      }))
      setSel(s => ({ ...s, status: v }))
    } catch (err) {
      alert(err.message || 'Could not update status')
    }
  }

  const list = useMemo(
    () =>
      (data?.issues || []).filter(
        i =>
          (sev === 'all' || i.severity === sev) &&
          (i.title + i.rule + i.source).toLowerCase().includes(q.toLowerCase())
      ),
    [data, sev, q]
  )

  const focus = i => {
    if (!ed.current || !i) return
    const { editor, monaco } = ed.current
    editor.revealLineInCenter(i.line)
    deco.current.set([
      {
        range: new monaco.Range(i.line, 1, i.line, 1),
        options: { isWholeLine: true, className: 'cf-line' },
      },
    ])
  }

  const onMount = (editor, monaco) => {
    ed.current = { editor, monaco }
    deco.current = editor.createDecorationsCollection([])
    if (data?.issues) {
      monaco.editor.setModelMarkers(
        editor.getModel(),
        'codeforge',
        data.issues.map(i => ({
          startLineNumber: i.line,
          endLineNumber: i.line,
          startColumn: 1,
          endColumn: 200,
          message: `${i.title} (${i.rule}) - Confidence ${Math.round((i.confidence || 0) * 100)}%`,
          severity: MARK[i.severity] || 2,
        }))
      )
    }
    focus(sel)
  }

  useEffect(() => focus(sel), [sel])

  if (!analysisId) {
    return (
      <div style={{ textAlign: 'center', padding: '60px 20px' }}>
        <FileCode2 size={40} style={{ color: 'var(--text-muted)', marginBottom: 12 }} />
        <h1>Analysis Results</h1>
        <p className="sub">Submit or paste a Python file in "New Analysis" to inspect findings here.</p>
      </div>
    )
  }

  if (error) return <p className="err">{error}</p>
  if (!data) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: 400, gap: 10 }}>
        <Loader2 className="spin" size={24} style={{ color: 'var(--accent)' }} />
        <span>Loading security analysis results...</span>
      </div>
    )
  }

  const st = sel && status[sel.id]
  const v = sel && VAL[sel.validation]
  const ValIcon = v ? v[2] : null

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Top Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <div>
          <h1 style={{ fontSize: 24, fontWeight: 800, margin: 0 }}>Inspection Results</h1>
          <p className="sub mono" style={{ display: 'flex', gap: 8, alignItems: 'center', margin: '4px 0 0', fontSize: 13 }}>
            <FileCode2 size={15} color="var(--accent)" />
            <span>{data.filename}</span>
            <span>•</span>
            <span style={{ fontWeight: 600, color: 'var(--text)' }}>{data.issues.length} detected findings</span>
          </p>
        </div>
      </div>

      <div className="split">
        {/* Left Column: Filter & Issue Cards */}
        <section className="left" aria-label="Detected Issues">
          {/* Search box */}
          <div className="search">
            <Search size={15} />
            <input
              aria-label="Search issues"
              placeholder="Search rule, title or tool..."
              value={q}
              onChange={e => setQ(e.target.value)}
            />
          </div>

          {/* Severity filter chips */}
          <div className="chips">
            {['all', ...ORDER].map(s => (
              <button
                key={s}
                className={'chip' + (sev === s ? ' on' : '')}
                onClick={() => setSev(s)}
              >
                {s}
              </button>
            ))}
          </div>

          {/* Issue list */}
          <div className="list">
            {list.length === 0 && (
              <p className="sub" style={{ padding: 16, textAlign: 'center' }}>
                No issues match your current filter.
              </p>
            )}
            {list.map(i => {
              const isSelected = sel?.id === i.id
              const itemStatus = status[i.id]
              const isML = i.source?.toLowerCase().includes('ml')
              const confPct = Math.round((i.confidence || 0) * 100)

              return (
                <div
                  key={i.id}
                  className={'issue-card' + (isSelected ? ' on' : '')}
                  style={{ '--c': `var(--${SEV[i.severity] || 'crit'})` }}
                  onClick={() => setSel(i)}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                      <span className="badge" style={{ '--c': `var(--${SEV[i.severity] || 'crit'})`, fontSize: 10, padding: '1px 6px' }}>
                        {i.severity?.toUpperCase()}
                      </span>
                      <span className="mono" style={{ fontSize: 11, fontWeight: 700, color: 'var(--text)' }}>
                        {i.rule}
                      </span>
                    </div>
                    <span className="mono" style={{ fontSize: 11, color: 'var(--text-dim)' }}>
                      line {i.line}
                    </span>
                  </div>

                  <div style={{ fontWeight: 600, fontSize: 13, lineHeight: 1.4, color: 'var(--text)', marginBottom: 8 }}>
                    {i.title}
                  </div>

                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 11 }}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: 4, color: 'var(--text-muted)' }}>
                      {isML ? <Cpu size={12} color="var(--purple)" /> : <Wrench size={12} color="var(--cyan)" />}
                      {i.source}
                    </span>

                    <span
                      style={{
                        fontFamily: 'var(--font-mono)',
                        fontWeight: 700,
                        color: isML ? 'var(--purple)' : confPct >= 85 ? 'var(--ok)' : 'var(--cyan)'
                      }}
                    >
                      {confPct}% conf
                    </span>
                  </div>

                  {itemStatus && (
                    <div style={{ marginTop: 6 }}>
                      <span
                        className="badge"
                        style={{
                          '--c': itemStatus === 'applied' ? 'var(--ok)' : 'var(--text-muted)',
                          fontSize: 10,
                          padding: '1px 6px'
                        }}
                      >
                        {itemStatus.toUpperCase()}
                      </span>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        </section>

        {/* Right Column: Monaco Code Editor + Detailed Finding Inspector */}
        <div className="right">
          {/* Top Half: Monaco Code Editor */}
          <div className="editor" style={{ display: 'flex', flexDirection: 'column' }}>
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '6px 14px',
                background: 'var(--surface2)',
                borderBottom: '1px solid var(--border)',
                fontSize: 12
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <span className="mono" style={{ color: 'var(--text-muted)' }}>Source Code View</span>
                {sel && (
                  <span className="badge" style={{ '--c': 'var(--accent)', fontSize: 10.5 }}>
                    Line {sel.line} Focused
                  </span>
                )}
              </div>
              <span className="mono" style={{ color: 'var(--text-dim)', fontSize: 11 }}>
                Python 3.12 (Monaco Editor)
              </span>
            </div>

            <div style={{ flex: 1, minHeight: 0 }}>
              <Editor
                language="python"
                value={data.code}
                theme={theme === 'dark' ? 'vs-dark' : 'light'}
                onMount={onMount}
                options={{
                  readOnly: false,
                  minimap: { enabled: false },
                  fontSize: 13,
                  fontFamily: 'IBM Plex Mono, monospace',
                  scrollBeyondLastLine: false,
                  wordWrap: 'on',
                  lineNumbers: 'on',
                  glyphMargin: true
                }}
              />
            </div>
          </div>

          {/* Bottom Half: Detailed Remediation & Confidence HUD Card */}
          <div className="card detail" style={{ padding: '20px 24px' }}>
            {!sel ? (
              <p className="sub" style={{ textAlign: 'center', padding: 24 }}>
                Select an issue from the list to view diagnosis, confidence metrics, and fix generation.
              </p>
            ) : (
              <>
                {/* Issue Title & HUD metadata */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12 }}>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                      <span className="badge" style={{ '--c': `var(--${SEV[sel.severity] || 'crit'})`, fontWeight: 700 }}>
                        {sel.severity?.toUpperCase()}
                      </span>
                      <span className="mono" style={{ fontWeight: 700, fontSize: 14 }}>
                        {sel.rule}
                      </span>
                    </div>
                    <h2 style={{ fontSize: 18, fontWeight: 700, margin: '4px 0 0' }}>{sel.title}</h2>
                  </div>

                  {st && (
                    <span
                      className="badge"
                      style={{
                        '--c': st === 'applied' ? 'var(--ok)' : 'var(--text-muted)',
                        padding: '4px 10px',
                        fontSize: 12,
                        fontWeight: 700
                      }}
                    >
                      STATUS: {st.toUpperCase()}
                    </span>
                  )}
                </div>

                {/* HUD Info Badges */}
                <div className="issue-hud">
                  <span className="badge" style={{ '--c': 'var(--cyan)' }}>
                    {sel.source.startsWith('ML') ? <Cpu size={13} /> : <Wrench size={13} />}
                    {sel.source}
                  </span>

                  <button
                    className="btn ghost sm"
                    style={{ fontSize: 11, padding: '2px 8px', height: 24 }}
                    onClick={() => focus(sel)}
                    title="Jump to line in editor"
                  >
                    Line {sel.line} ↗
                  </button>
                </div>

                {/* Prominent Confidence Meter Widget */}
                <ConfidenceMeter confidence={sel.confidence} source={sel.source} />

                {/* Diagnosis Sections */}
                {sel.what && (
                  <div className="diagnosis-box">
                    <div className="diagnosis-box-title" style={{ color: 'var(--crit)' }}>
                      <AlertCircle size={14} /> What is wrong
                    </div>
                    <p style={{ margin: 0, fontSize: 13, lineHeight: 1.5, color: 'var(--text)' }}>
                      {sel.what}
                    </p>
                  </div>
                )}

                {sel.why && (
                  <div className="diagnosis-box">
                    <div className="diagnosis-box-title" style={{ color: 'var(--high)' }}>
                      <ShieldAlert size={14} /> Why it matters
                    </div>
                    <p style={{ margin: 0, fontSize: 13, lineHeight: 1.5, color: 'var(--text)' }}>
                      {sel.why}
                    </p>
                  </div>
                )}

                {sel.how && (
                  <div className="diagnosis-box">
                    <div className="diagnosis-box-title" style={{ color: 'var(--accent)' }}>
                      <CheckCircle2 size={14} /> Recommended Remediation
                    </div>
                    <p style={{ margin: 0, fontSize: 13, lineHeight: 1.5, color: 'var(--text)' }}>
                      {sel.how}
                    </p>
                  </div>
                )}

                {/* Suggested Diff and Validation State */}
                {sel.fix_diff ? (
                  <div style={{ marginTop: 16 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                      <h3 style={{ fontSize: 14, fontWeight: 700, margin: 0 }}>Synthesized Fix Diff</h3>
                      {v && (
                        <span
                          className="badge"
                          style={{
                            '--c': `var(--${v[1]})`,
                            fontSize: 11,
                            padding: '3px 8px',
                            gap: 4
                          }}
                        >
                          {ValIcon && <ValIcon size={13} />}
                          {v[0]}
                        </span>
                      )}
                    </div>
                    <div className="diff mono" style={{ fontSize: 12 }}>
                      {sel.fix_diff.split('\n').map((l, n) => (
                        <div key={n} className={l[0] === '+' ? 'a' : l[0] === '-' ? 'd' : ''}>
                          {l}
                        </div>
                      ))}
                    </div>
                  </div>
                ) : (
                  <div
                    style={{
                      marginTop: 16,
                      padding: 14,
                      background: 'var(--surface2)',
                      borderRadius: 8,
                      border: '1px dashed var(--border)',
                      fontSize: 12,
                      color: 'var(--text-muted)',
                      display: 'flex',
                      alignItems: 'center',
                      gap: 8
                    }}
                  >
                    <Sparkles size={16} color="var(--purple)" />
                    <span>No patch generated yet. Click "Generate Fix" below to synthesize an AST-validated repair.</span>
                  </div>
                )}

                {/* Action Buttons Toolbar */}
                <div className="actions" style={{ marginTop: 18, display: 'flex', gap: 10, flexWrap: 'wrap' }}>
                  <button
                    className="btn"
                    disabled={generating || !!st}
                    onClick={generateFix}
                    title="Synthesize an AI fix and run honest validation"
                  >
                    {generating ? <Loader2 size={15} className="spin" /> : <Wand2 size={15} />}
                    {generating ? 'Synthesizing...' : 'Generate Fix'}
                  </button>

                  <button
                    className="btn pri"
                    disabled={sel.validation !== 'validated' || !!st || generating}
                    onClick={() => mark('applied')}
                    title={sel.validation === 'validated' ? 'Apply patch to source code' : 'Only validated fixes can be safely applied'}
                  >
                    <Check size={15} />
                    Apply Fix
                  </button>

                  <button
                    className="btn"
                    disabled={!sel.fix_diff || !!st || generating}
                    onClick={() => mark('rejected')}
                    title="Reject generated patch"
                  >
                    <X size={15} />
                    Reject
                  </button>

                  <button
                    className="btn"
                    disabled={!!st || generating}
                    onClick={() => mark('ignored')}
                    title="Ignore finding"
                  >
                    <EyeOff size={15} />
                    Ignore
                  </button>
                </div>

                {genError && (
                  <p className="err" style={{ marginTop: 10, fontSize: 12 }}>
                    {genError}
                  </p>
                )}
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
