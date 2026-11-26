import { useState, useEffect } from 'react'
import { apiUrl } from './api'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Lock,
  Mail,
  User,
  Eye,
  EyeOff,
  ArrowRight,
  Check,
  AlertCircle,
  Hammer,
  CheckCircle2,
  Circle,
  ShieldCheck,
} from 'lucide-react'

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
const USERNAME_REGEX = /^[a-zA-Z0-9_]{3,30}$/

export default function Auth({ initialMode = 'login', onSuccess, onBackToLanding }) {
  const [mode, setMode] = useState(initialMode) // 'login' | 'signup'

  // Form values
  const [email, setEmail] = useState('')
  const [username, setUsername] = useState('')
  const [name, setName] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')

  // UI state
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [serverError, setServerError] = useState('')

  // Field touched state for inline validation feedback
  const [touched, setTouched] = useState({
    email: false,
    username: false,
    name: false,
    password: false,
    confirmPassword: false,
  })

  useEffect(() => {
    setMode(initialMode)
    setServerError('')
    setTouched({ email: false, username: false, name: false, password: false, confirmPassword: false })
  }, [initialMode])

  const markTouched = field => {
    setTouched(prev => ({ ...prev, [field]: true }))
  }

  const switchMode = nextMode => {
    setMode(nextMode)
    setServerError('')
    setPassword('')
    setConfirmPassword('')
    setTouched({ email: false, username: false, name: false, password: false, confirmPassword: false })
  }

  // ── Password Strength Checks ─────────────────────────────────────────────
  const pwdChecks = {
    length: password.length >= 9,
    upper: /[A-Z]/.test(password),
    lower: /[a-z]/.test(password),
    number: /[0-9]/.test(password),
    special: /[^A-Za-z0-9]/.test(password),
  }

  const pwdScore = [
    pwdChecks.length,
    pwdChecks.upper && pwdChecks.lower,
    pwdChecks.number,
    pwdChecks.special,
  ].filter(Boolean).length

  const strengthLabels = ['Too Weak', 'Fair', 'Good', 'Strong']
  const strengthColors = ['var(--crit)', 'var(--high)', 'var(--med)', 'var(--ok)']

  // ── Strict Validation Rules ──────────────────────────────────────────────
  const errors = {}

  if (!email.trim()) {
    errors.email = 'Email address is required.'
  } else if (!EMAIL_REGEX.test(email.trim())) {
    errors.email = 'Enter a valid email address (e.g. name@company.com).'
  }

  if (!password) {
    errors.password = 'Password is required.'
  } else if (password.length <= 8) {
    errors.password = `Password must be more than 8 characters (${password.length}/9 minimum).`
  } else if (mode === 'signup') {
    if (!pwdChecks.upper || !pwdChecks.lower) {
      errors.password = 'Include both uppercase and lowercase letters.'
    } else if (!pwdChecks.number) {
      errors.password = 'Include at least one number (0-9).'
    } else if (!pwdChecks.special) {
      errors.password = 'Include at least one special character (!@#$...).'
    }
  }

  if (mode === 'signup') {
    if (!name.trim()) {
      errors.name = 'Full name is required.'
    } else if (name.trim().length < 2) {
      errors.name = 'Minimum 2 characters.'
    }

    if (!username.trim()) {
      errors.username = 'Username is required.'
    } else if (!USERNAME_REGEX.test(username.trim())) {
      errors.username = '3–30 chars: letters, numbers, or _ only.'
    }

    if (!confirmPassword) {
      errors.confirmPassword = 'Please confirm your password.'
    } else if (confirmPassword !== password) {
      errors.confirmPassword = 'Passwords do not match.'
    }
  }

  const isValid = Object.keys(errors).length === 0

  // ── Strict Form Submission (Database-backed) ─────────────────────────────
  const handleSubmit = async e => {
    e.preventDefault()
    setServerError('')

    setTouched({
      email: true,
      username: true,
      name: true,
      password: true,
      confirmPassword: true,
    })

    if (!isValid) return

    setLoading(true)

    const trimmedEmail = email.trim().toLowerCase()
    const endpoint = mode === 'login' ? '/api/auth/login/' : '/api/auth/register/'
    const payload =
      mode === 'login'
        ? { email: trimmedEmail, password }
        : {
            email: trimmedEmail,
            username: username.trim().toLowerCase(),
            name: name.trim(),
            password,
          }

    try {
      const res = await fetch(apiUrl(endpoint), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })

      const data = await res.json().catch(() => ({}))
      if (!res.ok || !data.token || !data.user) {
        throw new Error(
          data.error ||
            (!res.ok
              ? `Authentication failed (HTTP ${res.status}). Check API server configuration.`
              : 'Authentication failed. Please check your email and password.')
        )
      }

      localStorage.setItem('cf_token', data.token)
      localStorage.setItem('cf_user', JSON.stringify(data.user))
      onSuccess && onSuccess(data.user)
    } catch (err) {
      setServerError(err.message || 'Authentication error. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const getInputStyle = field => {
    if (!touched[field]) return {}
    if (errors[field]) {
      return { borderColor: 'var(--crit)', boxShadow: '0 0 0 2px var(--crit-soft)' }
    }
    return { borderColor: 'var(--ok)' }
  }

  return (
    <div className="auth-container">
      <motion.div
        className="auth-card"
        initial={{ opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.22 }}
      >
        {/* Brand & Title */}
        <div className="auth-header">
          <div
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 9,
              cursor: 'pointer',
              marginBottom: 14,
            }}
            onClick={onBackToLanding}
          >
            <div className="brand-icon">
              <Hammer size={18} />
            </div>
            <span style={{ fontSize: 20, fontWeight: 800, letterSpacing: -0.5 }}>
              Code<span style={{ color: 'var(--accent)' }}>Forge</span>
            </span>
          </div>
          <h1 style={{ fontSize: 22, fontWeight: 800, margin: 0, letterSpacing: '-0.02em' }}>
            {mode === 'login' ? 'Sign In to Your Workspace' : 'Create Your Account'}
          </h1>
          <p className="sub" style={{ margin: '6px 0 0', fontSize: 13 }}>
            {mode === 'login'
              ? 'Use your registered email and password to access your private scans'
              : 'Register with a verified email and strong password — your work stays private'}
          </p>
        </div>

        {/* Tab Switcher */}
        <div className="auth-tabs" role="tablist">
          <button
            type="button"
            role="tab"
            aria-selected={mode === 'login'}
            className={'auth-tab-btn' + (mode === 'login' ? ' active' : '')}
            onClick={() => switchMode('login')}
          >
            Sign In
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={mode === 'signup'}
            className={'auth-tab-btn' + (mode === 'signup' ? ' active' : '')}
            onClick={() => switchMode('signup')}
          >
            Create Account
          </button>
        </div>

        {/* Server Error Alert */}
        <AnimatePresence>
          {serverError && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              style={{
                background: 'var(--crit-soft)',
                border: '1px solid var(--crit)',
                borderRadius: 8,
                padding: '10px 12px',
                color: 'var(--crit)',
                fontSize: 13,
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                marginBottom: 16,
              }}
            >
              <AlertCircle size={16} style={{ flexShrink: 0 }} />
              <span>{serverError}</span>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Form */}
        <form onSubmit={handleSubmit} className="auth-form" noValidate>
          {mode === 'signup' && (
            <div className="auth-row-2">
              {/* Full Name */}
              <div className="form-field">
                <div className="form-label-row">
                  <label htmlFor="auth-name" className="form-label">Full Name</label>
                  {touched.name && !errors.name && (
                    <span style={{ fontSize: 11, color: 'var(--ok)', display: 'flex', alignItems: 'center', gap: 3 }}>
                      <Check size={12} /> Valid
                    </span>
                  )}
                </div>
                <div className="auth-input-wrap">
                  <span className="auth-input-icon">
                    <User size={15} />
                  </span>
                  <input
                    id="auth-name"
                    type="text"
                    className="auth-input"
                    style={getInputStyle('name')}
                    placeholder="Alex Vance"
                    value={name}
                    onChange={e => {
                      setName(e.target.value)
                      setServerError('')
                    }}
                    onBlur={() => markTouched('name')}
                  />
                </div>
                {touched.name && errors.name && (
                  <span className="auth-field-error">
                    <AlertCircle size={12} style={{ flexShrink: 0 }} /> {errors.name}
                  </span>
                )}
              </div>

              {/* Username */}
              <div className="form-field">
                <div className="form-label-row">
                  <label htmlFor="auth-username" className="form-label">Username</label>
                  {touched.username && !errors.username && (
                    <span style={{ fontSize: 11, color: 'var(--ok)', display: 'flex', alignItems: 'center', gap: 3 }}>
                      <Check size={12} /> Valid
                    </span>
                  )}
                </div>
                <div className="auth-input-wrap">
                  <span className="auth-input-icon mono" style={{ fontSize: 13, fontWeight: 700 }}>
                    @
                  </span>
                  <input
                    id="auth-username"
                    type="text"
                    className="auth-input"
                    style={getInputStyle('username')}
                    placeholder="alex_vance"
                    value={username}
                    onChange={e => {
                      setUsername(e.target.value.toLowerCase().replace(/[^a-z0-9_]/g, ''))
                      setServerError('')
                    }}
                    onBlur={() => markTouched('username')}
                  />
                </div>
                {touched.username && errors.username && (
                  <span className="auth-field-error">
                    <AlertCircle size={12} style={{ flexShrink: 0 }} /> {errors.username}
                  </span>
                )}
              </div>
            </div>
          )}

          {/* Email Address */}
          <div className="form-field">
            <div className="form-label-row">
              <label htmlFor="auth-email" className="form-label">Email Address</label>
              {touched.email && !errors.email ? (
                <span style={{ fontSize: 11, color: 'var(--ok)', display: 'flex', alignItems: 'center', gap: 3 }}>
                  <Check size={12} /> Valid format
                </span>
              ) : (
                <span className="form-hint">name@company.com</span>
              )}
            </div>
            <div className="auth-input-wrap">
              <span className="auth-input-icon">
                <Mail size={15} />
              </span>
              <input
                id="auth-email"
                type="email"
                autoComplete="email"
                className="auth-input"
                style={getInputStyle('email')}
                placeholder="name@company.com"
                value={email}
                onChange={e => {
                  setEmail(e.target.value)
                  setServerError('')
                }}
                onBlur={() => markTouched('email')}
              />
            </div>
            {touched.email && errors.email && (
              <span className="auth-field-error">
                <AlertCircle size={12} style={{ flexShrink: 0 }} /> {errors.email}
              </span>
            )}
          </div>

          {/* Password */}
          <div className="form-field">
            <div className="form-label-row">
              <label htmlFor="auth-password" className="form-label">Password</label>
              <span
                className="form-hint"
                style={{
                  color:
                    password && password.length <= 8
                      ? 'var(--crit)'
                      : password.length > 8
                        ? 'var(--ok)'
                        : 'var(--text-dim)',
                }}
              >
                {password ? `${password.length} chars (min 9)` : 'Min 9 characters'}
              </span>
            </div>
            <div className="password-input-wrap">
              <span className="auth-input-icon">
                <Lock size={15} />
              </span>
              <input
                id="auth-password"
                type={showPassword ? 'text' : 'password'}
                autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                className="auth-input has-toggle"
                style={getInputStyle('password')}
                placeholder={mode === 'login' ? 'Enter your password' : 'Create a strong password'}
                value={password}
                onChange={e => {
                  setPassword(e.target.value)
                  setServerError('')
                }}
                onBlur={() => markTouched('password')}
              />
              <button
                type="button"
                className="password-toggle-btn"
                onClick={() => setShowPassword(!showPassword)}
                tabIndex={-1}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? <EyeOff size={15} /> : <Eye size={15} />}
              </button>
            </div>

            {touched.password && errors.password && (
              <span className="auth-field-error">
                <AlertCircle size={12} style={{ flexShrink: 0 }} /> {errors.password}
              </span>
            )}

            {/* Signup: Password strength meter & strict criteria */}
            {mode === 'signup' && (
              <div
                style={{
                  marginTop: 4,
                  padding: '10px 12px',
                  background: 'var(--surface2)',
                  borderRadius: 8,
                  border: '1px solid var(--border)',
                }}
              >
                {password && (
                  <div style={{ marginBottom: 8 }}>
                    <div className="pwd-strength-bar" style={{ marginTop: 0 }}>
                      {[0, 1, 2, 3].map(lvl => (
                        <div
                          key={lvl}
                          className="pwd-meter-segment"
                          style={{
                            background: pwdScore > lvl ? strengthColors[pwdScore - 1] : undefined,
                          }}
                        />
                      ))}
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, marginTop: 4, color: 'var(--text-muted)' }}>
                      <span>
                        Strength:{' '}
                        <b style={{ color: strengthColors[Math.max(0, pwdScore - 1)] }}>
                          {strengthLabels[Math.max(0, pwdScore - 1)]}
                        </b>
                      </span>
                      <span>{pwdScore}/4 criteria</span>
                    </div>
                  </div>
                )}

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px 10px', fontSize: 11 }}>
                  {[
                    { label: '9+ characters', met: pwdChecks.length },
                    { label: 'Upper & lowercase', met: pwdChecks.upper && pwdChecks.lower },
                    { label: 'Number (0-9)', met: pwdChecks.number },
                    { label: 'Special symbol (!@#$)', met: pwdChecks.special },
                  ].map(c => (
                    <div
                      key={c.label}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: 6,
                        color: c.met ? 'var(--ok)' : 'var(--text-dim)',
                      }}
                    >
                      {c.met ? (
                        <CheckCircle2 size={12} color="var(--ok)" style={{ flexShrink: 0 }} />
                      ) : (
                        <Circle size={12} style={{ flexShrink: 0 }} />
                      )}
                      <span>{c.label}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Confirm Password (Signup only) */}
          {mode === 'signup' && (
            <div className="form-field">
              <div className="form-label-row">
                <label htmlFor="auth-confirm-password" className="form-label">Confirm Password</label>
                {confirmPassword && confirmPassword === password && (
                  <span style={{ fontSize: 11, color: 'var(--ok)', display: 'flex', alignItems: 'center', gap: 3 }}>
                    <Check size={12} /> Passwords match
                  </span>
                )}
              </div>
              <div className="password-input-wrap">
                <span className="auth-input-icon">
                  <Lock size={15} />
                </span>
                <input
                  id="auth-confirm-password"
                  type={showConfirmPassword ? 'text' : 'password'}
                  autoComplete="new-password"
                  className="auth-input has-toggle"
                  style={getInputStyle('confirmPassword')}
                  placeholder="Re-enter your password"
                  value={confirmPassword}
                  onChange={e => {
                    setConfirmPassword(e.target.value)
                    setServerError('')
                  }}
                  onBlur={() => markTouched('confirmPassword')}
                />
                <button
                  type="button"
                  className="password-toggle-btn"
                  onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                  tabIndex={-1}
                  aria-label={showConfirmPassword ? 'Hide confirm password' : 'Show confirm password'}
                >
                  {showConfirmPassword ? <EyeOff size={15} /> : <Eye size={15} />}
                </button>
              </div>
              {touched.confirmPassword && errors.confirmPassword && (
                <span className="auth-field-error">
                  <AlertCircle size={12} style={{ flexShrink: 0 }} /> {errors.confirmPassword}
                </span>
              )}
            </div>
          )}

          {/* Submit Button */}
          <button
            type="submit"
            className="btn pri"
            disabled={loading}
            style={{
              width: '100%',
              height: 42,
              marginTop: 6,
              fontSize: 14,
              fontWeight: 600,
              justifyContent: 'center',
            }}
          >
            {loading ? (
              <span className="spin" style={{ display: 'inline-block' }}>⟳</span>
            ) : (
              <>
                <span>{mode === 'login' ? 'Sign In to Workspace' : 'Create Account'}</span>
                <ArrowRight size={16} />
              </>
            )}
          </button>
        </form>

        {/* Security Notice */}
        <div
          style={{
            marginTop: 18,
            padding: '10px 12px',
            borderRadius: 8,
            background: 'var(--surface2)',
            border: '1px solid var(--border)',
            display: 'flex',
            alignItems: 'center',
            gap: 8,
            fontSize: 12,
            color: 'var(--text-muted)',
          }}
        >
          <ShieldCheck size={16} color="var(--accent)" style={{ flexShrink: 0 }} />
          <span>
            Credentials are securely hashed in the database. Every account has its own isolated scans and dashboard.
          </span>
        </div>

        {/* Mode toggle & Back to Landing */}
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8, marginTop: 18 }}>
          <div style={{ fontSize: 12.5, color: 'var(--text-muted)' }}>
            {mode === 'login' ? "Don't have an account? " : 'Already have an account? '}
            <button
              type="button"
              onClick={() => switchMode(mode === 'login' ? 'signup' : 'login')}
              style={{ color: 'var(--accent)', fontWeight: 600 }}
            >
              {mode === 'login' ? 'Create Account' : 'Sign In'}
            </button>
          </div>
          <button
            type="button"
            className="btn ghost sm"
            style={{ fontSize: 12, color: 'var(--text-dim)' }}
            onClick={onBackToLanding}
          >
            ← Return to Landing Page
          </button>
        </div>
      </motion.div>
    </div>
  )
}
