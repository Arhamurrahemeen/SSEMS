import { useState } from 'react'
import { UserPlus, LogIn } from 'lucide-react'
import { login, registerStudent } from '../api'
import { FormField, MessageBox } from './UI'
import { SsemsLogo } from './SsemsLogo'

const emptyRegister = {
  full_name: '',
  email: '',
  password: '',
  roll_number: '',
  department: '',
  phone: '',
  program: '',
  semester: '',
}

export function AuthScreen({ onAuthenticated }) {
  const [mode, setMode] = useState('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [regForm, setRegForm] = useState(emptyRegister)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  async function handleLoginSubmit(e) {
    e.preventDefault()
    setError('')
    setSuccess('')
    setLoading(true)

    try {
      await login(email, password)
      onAuthenticated(sessionStorage.getItem('ssems_token'))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleRegisterSubmit(e) {
    e.preventDefault()
    setError('')
    setSuccess('')
    setLoading(true)

    try {
      await registerStudent({
        full_name: regForm.full_name.trim(),
        email: regForm.email.trim(),
        password: regForm.password,
        roll_number: regForm.roll_number.trim(),
        department: regForm.department.trim(),
        phone: regForm.phone.trim() || null,
        program: regForm.program.trim() || null,
        semester: regForm.semester ? Number(regForm.semester) : null,
      })
      setSuccess(
        'Registration submitted! An administrator must verify your account before you can sign in.'
      )
      setRegForm(emptyRegister)
      setMode('login')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div
      className="app-shell"
      style={{
        minHeight: '100vh',
        display: 'grid',
        placeItems: 'center',
        padding: 20,
      }}
    >
      <div
        className="panel"
        style={{
          width: '100%',
          maxWidth: mode === 'register' ? 560 : 420,
          padding: 32,
        }}
      >
        <SsemsLogo
          variant="full"
          size={44}
          subtitle="Student Society & Event Management"
        />

        <h2 style={{ marginTop: 20, marginBottom: 4 }}>
          {mode === 'login' ? 'Welcome to SSEMS' : 'Student Registration'}
        </h2>
        <p style={{ color: '#8d91a4', fontSize: 12, marginTop: 0, marginBottom: 20 }}>
          {mode === 'login'
            ? 'Sign in to access campus societies and events.'
            : 'Create your SSEMS student account. Admin verification is required.'}
        </p>

        {success && <MessageBox type="success">{success}</MessageBox>}
        {error && <MessageBox type="error">{error}</MessageBox>}

        {mode === 'login' ? (
          <form onSubmit={handleLoginSubmit} style={{ display: 'grid', gap: 14 }}>
            <FormField label="Email address">
              <input
                className="auth-input"
                type="email"
                value={email}
                onChange={e => setEmail(e.target.value)}
                placeholder="Enter your email"
                required
              />
            </FormField>

            <FormField label="Password">
              <input
                className="auth-input"
                type="password"
                value={password}
                onChange={e => setPassword(e.target.value)}
                placeholder="Enter your password"
                required
              />
            </FormField>

            <button
              className="primary-button"
              type="submit"
              disabled={loading}
              style={{ width: '100%', justifyContent: 'center', marginTop: 6 }}
            >
              <LogIn size={16} />
              {loading ? 'Signing in...' : 'Sign in'}
            </button>
          </form>
        ) : (
          <form onSubmit={handleRegisterSubmit} className="modal-form-grid">
            <FormField label="Full name" full>
              <input
                value={regForm.full_name}
                onChange={e => setRegForm({ ...regForm, full_name: e.target.value })}
                placeholder="e.g. Ayesha Khan"
                minLength={3}
                maxLength={120}
                required
              />
            </FormField>

            <FormField label="University email" full>
              <input
                type="email"
                value={regForm.email}
                onChange={e => setRegForm({ ...regForm, email: e.target.value })}
                placeholder="student@university.edu.pk"
                required
              />
            </FormField>

            <FormField label="Roll number">
              <input
                value={regForm.roll_number}
                onChange={e => setRegForm({ ...regForm, roll_number: e.target.value })}
                placeholder="e.g. BSAI-24-001"
                required
              />
            </FormField>

            <FormField label="Department">
              <input
                value={regForm.department}
                onChange={e => setRegForm({ ...regForm, department: e.target.value })}
                placeholder="e.g. Artificial Intelligence"
                required
              />
            </FormField>

            <FormField label="Program">
              <input
                value={regForm.program}
                onChange={e => setRegForm({ ...regForm, program: e.target.value })}
                placeholder="e.g. BS AI"
              />
            </FormField>

            <FormField label="Semester">
              <input
                type="number"
                min={1}
                max={12}
                value={regForm.semester}
                onChange={e => setRegForm({ ...regForm, semester: e.target.value })}
                placeholder="1-12"
              />
            </FormField>

            <FormField label="Phone">
              <input
                value={regForm.phone}
                onChange={e => setRegForm({ ...regForm, phone: e.target.value })}
                placeholder="Optional"
              />
            </FormField>

            <FormField label="Password">
              <input
                type="password"
                minLength={8}
                value={regForm.password}
                onChange={e => setRegForm({ ...regForm, password: e.target.value })}
                placeholder="Minimum 8 characters"
                required
              />
            </FormField>

            <div style={{ gridColumn: '1 / -1', marginTop: 4 }}>
              <button
                className="primary-button"
                type="submit"
                disabled={loading}
                style={{ width: '100%', justifyContent: 'center' }}
              >
                <UserPlus size={16} />
                {loading ? 'Submitting...' : 'Create student account'}
              </button>
            </div>
          </form>
        )}

        <div
          style={{
            marginTop: 18,
            paddingTop: 16,
            borderTop: '1px solid #f0f1f5',
            textAlign: 'center',
            fontSize: 12,
            color: '#64748b',
          }}
        >
          {mode === 'login' ? (
            <>
              New student?{' '}
              <button
                type="button"
                className="text-button"
                style={{ display: 'inline-flex' }}
                onClick={() => {
                  setMode('register')
                  setError('')
                  setSuccess('')
                }}
              >
                Register here
              </button>
            </>
          ) : (
            <>
              Already have an account?{' '}
              <button
                type="button"
                className="text-button"
                style={{ display: 'inline-flex' }}
                onClick={() => {
                  setMode('login')
                  setError('')
                }}
              >
                Back to sign in
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
