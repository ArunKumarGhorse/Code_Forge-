import { useEffect, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import {
  LayoutDashboard,
  FilePlus2,
  Sun,
  Moon,
  Hammer,
  History as HistoryIcon,
  Globe,
  LogIn,
  LogOut,
  User as UserIcon,
  Sparkles,
} from 'lucide-react'
import LandingPage from './LandingPage'
import Auth from './Auth'
import Dashboard from './Dashboard'
import NewAnalysis from './NewAnalysis'
import Results from './Results'
import History from './History'
import { apiUrl } from './api'

// Nav items inside the workspace: Dashboard -> New Analysis -> History
const NAV = [
  ['dash', 'Dashboard', LayoutDashboard],
  ['new', 'New Analysis', FilePlus2],
  ['history', 'History', HistoryIcon],
]

export default function App() {
  // Check if user has a valid stored token & user object
  const [user, setUser] = useState(() => {
    try {
      const token = localStorage.getItem('cf_token')
      const stored = localStorage.getItem('cf_user')
      if (!token || !stored || token === 'demo-token' || token.includes('cf-token-demo')) {
        localStorage.removeItem('cf_token')
        localStorage.removeItem('cf_user')
        return null
      }
      return JSON.parse(stored)
    } catch {
      return null
    }
  })

  // Start on landing page (or dashboard if already logged in with a token)
  const [page, setPage] = useState(() => {
    const token = localStorage.getItem('cf_token')
    const stored = localStorage.getItem('cf_user')
    return token && stored && !token.includes('demo') ? 'dash' : 'landing'
  })
  const [authMode, setAuthMode] = useState('login') // 'login' | 'signup'

  const [analysisId, setAnalysisId] = useState(null)
  const [theme, setTheme] = useState(() =>
    localStorage.getItem('cf-theme') || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'))

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('cf-theme', theme)
  }, [theme])

  // Strictly verify token against backend on startup / user change
  useEffect(() => {
    const token = localStorage.getItem('cf_token')
    if (!token) return
    fetch(apiUrl('/api/auth/me/'), {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then(async res => {
        if (res.status === 401) {
          localStorage.removeItem('cf_token')
          localStorage.removeItem('cf_user')
          setUser(null)
          setAnalysisId(null)
          setPage('auth')
          return
        }
        if (res.ok) {
          const data = await res.json()
          if (data.authenticated && data.user) {
            localStorage.setItem('cf_user', JSON.stringify(data.user))
            setUser(data.user)
          }
        }
      })
      .catch(() => {})
  }, [])

  const handleLoginSuccess = (userData) => {
    setAnalysisId(null)
    setUser(userData)
    setPage('dash')
  }

  const handleLogout = () => {
    localStorage.removeItem('cf_token')
    localStorage.removeItem('cf_user')
    setAnalysisId(null)
    setUser(null)
    setPage('auth')
    setAuthMode('login')
  }

  const openAnalysis = (id) => {
    setAnalysisId(id)
    setPage('res')
  }

  const handleAnalysisDone = (id) => {
    openAnalysis(id)
  }

  // ── 1. Full-screen Landing Page ──────────────────────────────────────────
  if (page === 'landing') {
    return (
      <LandingPage
        theme={theme}
        onToggleTheme={() => setTheme(t => t === 'dark' ? 'light' : 'dark')}
        onLaunchApp={() => setPage(user ? 'dash' : 'auth')}
        onOpenAuth={(mode) => {
          setAuthMode(mode || 'login')
          setPage('auth')
        }}
        user={user}
      />
    )
  }

  // ── 2. Full-screen Auth (Login / Sign Up) Page ───────────────────────────
  if (page === 'auth' || !user) {
    return (
      <Auth
        initialMode={authMode}
        onSuccess={handleLoginSuccess}
        onBackToLanding={() => setPage('landing')}
      />
    )
  }

  // ── 3. Workspace Pages ───────────────────────────────────────────────────
  const pages = {
    dash: (
      <Dashboard
        key={user.id}
        user={user}
        onNew={() => setPage('new')}
        onSelect={openAnalysis}
        onGoToHistory={() => setPage('history')}
      />
    ),
    new: (
      <NewAnalysis
        key={user.id}
        theme={theme}
        onDone={handleAnalysisDone}
      />
    ),
    res: (
      <Results
        key={`${user.id}-${analysisId || 'none'}`}
        theme={theme}
        analysisId={analysisId}
      />
    ),
    history: (
      <History
        key={user.id}
        onSelect={openAnalysis}
        onNew={() => setPage('new')}
      />
    ),
  }

  // Full-height zero-padding layout for editor
  const isFullHeightPage = page === 'new'

  return (
    <div className="app" style={isFullHeightPage ? { height: '100vh', overflow: 'hidden' } : {}}>
      {/* ── Sidebar ──────────────────────────────────────────────────────── */}
      <aside className="side">
        {/* Brand */}
        <div
          className="brand"
          style={{ cursor: 'pointer' }}
          onClick={() => setPage('landing')}
          title="Go to Landing Page"
        >
          <Hammer size={20} />
          <span>CodeForge</span>
        </div>

        {/* Workspace Navigation */}
        <nav aria-label="Main">
          {NAV.map(([k, label, Icon]) => (
            <button
              key={k}
              className={'nav' + (page === k ? ' on' : '')}
              onClick={() => setPage(k)}
              aria-current={page === k ? 'page' : undefined}
              title={label}
            >
              <Icon size={18} />
              <span>{label}</span>
            </button>
          ))}
        </nav>

        <div style={{ flex: 1 }} />

        {/* Landing Page link */}
        <button
          className="nav"
          onClick={() => setPage('landing')}
          title="Return to Landing Page"
        >
          <Globe size={18} />
          <span>Landing Page</span>
        </button>

        {/* Theme toggle */}
        <button
          className="nav"
          onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
          aria-label="Toggle dark or light theme"
        >
          {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
          <span>{theme === 'dark' ? 'Light mode' : 'Dark mode'}</span>
        </button>

        {/* User Profile / Auth Area */}
        <div
          style={{
            marginTop: 8,
            paddingTop: 10,
            borderTop: '1px solid var(--border)',
          }}
        >
          {user ? (
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                padding: '6px 8px',
                borderRadius: 8,
                background: 'var(--surface2)',
              }}
            >
              {user.avatar ? (
                <img
                  src={user.avatar}
                  alt={user.name || user.username}
                  style={{ width: 28, height: 28, borderRadius: '50%', objectFit: 'cover' }}
                />
              ) : (
                <div
                  style={{
                    width: 28,
                    height: 28,
                    borderRadius: '50%',
                    background: 'var(--accent-soft)',
                    color: 'var(--accent)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: 12,
                    fontWeight: 700,
                  }}
                >
                  {(user.name || user.username || 'U')[0].toUpperCase()}
                </div>
              )}
              <div style={{ flex: 1, minWidth: 0, overflow: 'hidden' }}>
                <div
                  style={{
                    fontSize: 12.5,
                    fontWeight: 600,
                    whiteSpace: 'nowrap',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                  }}
                >
                  {user.name || user.username}
                </div>
                <div
                  style={{
                    fontSize: 11,
                    color: 'var(--text-muted)',
                    whiteSpace: 'nowrap',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                  }}
                >
                  {user.role || 'Pro Developer'}
                </div>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                title="Sign Out"
                style={{
                  background: 'none',
                  border: 'none',
                  cursor: 'pointer',
                  color: 'var(--text-muted)',
                  display: 'flex',
                  padding: 4,
                  borderRadius: 4,
                }}
                onMouseEnter={e => e.currentTarget.style.color = 'var(--crit)'}
                onMouseLeave={e => e.currentTarget.style.color = 'var(--text-muted)'}
              >
                <LogOut size={16} />
              </button>
            </div>
          ) : (
            <button
              className="btn sm pri"
              style={{ width: '100%', justifyContent: 'center' }}
              onClick={() => {
                setAuthMode('login')
                setPage('auth')
              }}
            >
              <LogIn size={15} />
              <span>Sign In / Register</span>
            </button>
          )}
        </div>
      </aside>

      {/* ── Main Workspace Body ───────────────────────────────────────────── */}
      <main
        className={isFullHeightPage ? '' : 'main'}
        style={isFullHeightPage
          ? { display: 'flex', flexDirection: 'column', minWidth: 0, height: '100vh', overflow: 'hidden' }
          : {}}
      >
        <AnimatePresence mode="wait">
          <motion.div
            key={page}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.15 }}
            style={isFullHeightPage ? { display: 'flex', flexDirection: 'column', height: '100%' } : {}}
          >
            {pages[page]}
          </motion.div>
        </AnimatePresence>
      </main>
    </div>
  )
}
