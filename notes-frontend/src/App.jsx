import { useState } from 'react'
import AuthForm from './AuthForm'
import Notes from './Notes'

export default function App() {
  const [token, setToken] = useState(localStorage.getItem('token'))

  function handleLogin(newToken) {
    localStorage.setItem('token', newToken)
    setToken(newToken)
  }

  function handleLogout() {
    localStorage.removeItem('token')
    setToken(null)
  }

  return (
    <main>
      {token ? <Notes onLogout={handleLogout} /> : <AuthForm onLogin={handleLogin} />}
    </main>
  )
}