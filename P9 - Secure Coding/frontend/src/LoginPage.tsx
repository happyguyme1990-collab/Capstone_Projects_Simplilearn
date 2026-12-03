import { FormEvent, useState } from 'react'
import { useAuth } from './AuthContext'
import './login.css'

export default function LoginPage() {
  const { login } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError('')
    try { await login(username.trim(), password); setPassword('') }
    catch { setError('Sign in failed. Check your username and password, then try again.') }
    finally { setBusy(false) }
  }

  return <main className="login-shell"><section className="login-card" aria-labelledby="login-title">
    <div className="login-brand"><span className="brand-icon">N</span><span><strong>NetPulse</strong><small>NETWORK OPERATIONS</small></span></div>
    <p className="eyebrow">SECURE WORKSPACE</p><h1 id="login-title">Welcome back</h1>
    <p className="login-copy">Sign in to monitor your network inventory.</p>
    {error && <div className="login-error" role="alert">{error}</div>}
    <form onSubmit={submit} className="login-form">
      <label htmlFor="username">Username</label><input id="username" autoComplete="username" required maxLength={64} value={username} onChange={event => setUsername(event.target.value)} />
      <label htmlFor="password">Password</label><div className="password-field"><input id="password" type={showPassword ? 'text' : 'password'} autoComplete="current-password" required value={password} onChange={event => setPassword(event.target.value)} /><button type="button" onClick={() => setShowPassword(value => !value)} aria-label={showPassword ? 'Hide password' : 'Show password'}>{showPassword ? 'Hide' : 'Show'}</button></div>
      <button className="primary-button login-submit" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
    </form><p className="login-note">Use the demo account credentials configured locally for this project.</p>
  </section></main>
}
