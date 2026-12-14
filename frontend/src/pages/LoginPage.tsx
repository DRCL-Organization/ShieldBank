import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router'

import { ApiError, hasSession, login } from '../api/client'
import { Button } from '../components/Button'
import { Field, INPUT_CLASSES } from '../components/Field'
import { ShieldMark } from '../components/ShieldMark'
import { plural } from '../lib/format'
import { useCountdown } from '../lib/useCountdown'

interface LoginState {
  from?: string
  expired?: boolean
}

export function LoginPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const state = (location.state ?? {}) as LoginState
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [blockedUntil, setBlockedUntil] = useState<number | null>(null)
  const blockedFor = useCountdown(blockedUntil)

  const signIn = useMutation({
    mutationFn: () => login(email, password),
    onSuccess: () => navigate(state.from ?? '/conturi', { replace: true }),
    onError: (error) => {
      if (error instanceof ApiError && error.status === 429 && error.retryAfter !== null) {
        setBlockedUntil(Date.now() + error.retryAfter * 1000)
      }
    },
  })

  if (hasSession() && !signIn.isPending) {
    return <Navigate to="/conturi" replace />
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    signIn.mutate()
  }

  const error = signIn.error instanceof ApiError ? signIn.error : null
  const fieldErrors = error?.fieldErrors ?? {}
  const generalError = error && error.status !== 429 && !fieldErrors.email && !fieldErrors.password

  return (
    <main className="flex min-h-dvh items-center justify-center bg-surface md:bg-canvas md:px-4">
      <title>Intră în cont · ShieldBank</title>
      <div className="w-full max-w-form bg-surface px-6 py-10 md:rounded-panel md:border md:border-line md:px-10">
        <p className="mb-8 flex items-center gap-2 text-title font-semibold">
          <ShieldMark className="size-6" />
          ShieldBank
        </p>
        <h1 className="mb-6 text-heading font-semibold">Intră în cont</h1>

        {state.expired && !error && (
          <p role="status" className="mb-6 text-label text-muted">
            Sesiunea a expirat. Intră din nou în cont.
          </p>
        )}

        <form noValidate onSubmit={submit} className="flex flex-col gap-5">
          <Field label="Email" errors={fieldErrors.email}>
            {({ id, describedBy, invalid }) => (
              <input
                id={id}
                type="email"
                autoComplete="username"
                inputMode="email"
                spellCheck={false}
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                aria-describedby={describedBy}
                aria-invalid={invalid}
                className={INPUT_CLASSES}
              />
            )}
          </Field>

          <Field label="Parolă" errors={fieldErrors.password}>
            {({ id, describedBy, invalid }) => (
              <div className="relative">
                <input
                  id={id}
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  aria-describedby={describedBy}
                  aria-invalid={invalid}
                  className={`${INPUT_CLASSES} pr-24`}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((shown) => !shown)}
                  aria-pressed={showPassword}
                  className="absolute inset-y-0 right-0 px-3 text-label font-semibold text-muted hover:text-primary"
                >
                  {showPassword ? 'Ascunde' : 'Arată'}
                </button>
              </div>
            )}
          </Field>

          <div aria-live="polite">
            {blockedFor > 0 && (
              <p className="text-label text-warning">
                Prea multe încercări. Încearcă din nou peste{' '}
                {plural(blockedFor, 'secundă', 'secunde')}.
              </p>
            )}
            {generalError && <p className="text-label text-bad">{error.message}</p>}
          </div>

          <Button
            type="submit"
            className="h-12 w-full"
            disabled={signIn.isPending || blockedFor > 0}
          >
            {signIn.isPending ? 'Se verifică…' : 'Intră în cont'}
          </Button>
        </form>
      </div>
    </main>
  )
}
