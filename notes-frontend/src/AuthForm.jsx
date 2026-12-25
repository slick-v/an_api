import { useState } from 'react'
import { login, register } from './api'

export default function AuthForm({ onLogin }) {
  const [isRegister, setIsRegister] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      if (isRegister) await register(email, password)
      const data = await login(email, password)
      onLogin(data.access_token)
    } catch (err) {
      setError(err.message)
      setLoading(false)
    }
  }

  return (
    <form className="card auth" onSubmit={handleSubmit}>
      <h1>{isRegister ? 'Create account' : 'Log in'}</h1>

      <label>
        Email
        <input
          type="email"
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
        />
      </label>

      <label>
        Password
        <input
          type="password"
          autoComplete={isRegister ? 'new-password' : 'current-password'}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />
      </label>

      {error && <p className="error" role="alert">{error}</p>}

      <button disabled={loading}>{isRegister ? 'Register' : 'Log in'}</button>
      <button
        type="button"
        className="link"
        onClick={() => {
          setIsRegister(!isRegister)
          setError('')
        }}
      >
        {isRegister ? 'Already have an account? Log in' : 'New here? Create an account'}
      </button>
    </form>
  )
}