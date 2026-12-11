import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../app/AuthContext'
import AuthShell from '../components/AuthShell'
import { Button, InlineAlert, TextField } from '../components/ui'
import { errorMessage } from '../lib/utils'

export default function Register() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [organizationName, setOrganizationName] = useState('')
  const [industry, setIndustry] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      await register({
        name: name.trim(),
        email: email.trim(),
        password,
        organization_name: organizationName.trim(),
        organization_industry: industry.trim(),
      })
      navigate('/', { replace: true })
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthShell title="Create your organization" subtitle="Register your company. You become its owner and can invite your team afterwards.">
      <form onSubmit={onSubmit} className="space-y-4">
        {error && <InlineAlert>{error}</InlineAlert>}
        <TextField label="Your full name" autoComplete="name" required minLength={2} value={name} onChange={(e) => setName(e.target.value)} />
        <TextField
          label="Email"
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="you@company.com"
        />
        <TextField
          label="Password"
          type="password"
          autoComplete="new-password"
          required
          minLength={8}
          maxLength={72}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          hint="At least 8 characters, with letters and numbers."
        />

        <TextField
          label="Organization name"
          autoComplete="organization"
          required
          minLength={2}
          maxLength={160}
          value={organizationName}
          onChange={(e) => setOrganizationName(e.target.value)}
        />
        <TextField
          label="Industry"
          maxLength={120}
          value={industry}
          onChange={(e) => setIndustry(e.target.value)}
          placeholder="e.g. Retail, SaaS, Education"
        />

        <Button type="submit" loading={submitting} className="w-full">
          Create organization
        </Button>
      </form>
      <p className="mt-6 text-center text-sm text-slate-500">
        Already have an account?{' '}
        <Link to="/login" className="font-medium text-forest-700 hover:text-forest-800">
          Sign in
        </Link>
      </p>
    </AuthShell>
  )
}
