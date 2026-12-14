const API_URL = import.meta.env.VITE_API_URL
const REFRESH_KEY = 'shieldbank.refresh'

const NETWORK_MESSAGE = 'Nu am putut ajunge la server. Verifică dacă rulează și încearcă din nou.'
const SESSION_EXPIRED_MESSAGE = 'Sesiunea a expirat. Intră din nou în cont.'

export class ApiError extends Error {
  status: number
  fieldErrors: Record<string, string[]>
  retryAfter: number | null

  constructor(
    status: number,
    message: string,
    fieldErrors: Record<string, string[]> = {},
    retryAfter: number | null = null,
  ) {
    super(message)
    this.status = status
    this.fieldErrors = fieldErrors
    this.retryAfter = retryAfter
  }
}

type Listener<T> = (value: T) => void

const sessionEndListeners = new Set<Listener<void>>()
const rateLimitListeners = new Set<Listener<number>>()

export function onSessionEnd(listener: Listener<void>): () => void {
  sessionEndListeners.add(listener)
  return () => sessionEndListeners.delete(listener)
}

export function onRateLimit(listener: Listener<number>): () => void {
  rateLimitListeners.add(listener)
  return () => rateLimitListeners.delete(listener)
}

let accessToken: string | null = null
let refreshInFlight: Promise<boolean> | null = null

export function hasSession(): boolean {
  return sessionStorage.getItem(REFRESH_KEY) !== null
}

function saveTokens(access: string, refresh: string): void {
  accessToken = access
  sessionStorage.setItem(REFRESH_KEY, refresh)
}

function clearTokens(): void {
  accessToken = null
  sessionStorage.removeItem(REFRESH_KEY)
}

async function send(path: string, init: RequestInit, token: string | null): Promise<Response> {
  const headers = new Headers(init.headers)
  headers.set('Accept', 'application/json')
  if (init.body) {
    headers.set('Content-Type', 'application/json')
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }
  try {
    return await fetch(`${API_URL}${path}`, {
      ...init,
      headers,
      credentials: 'omit',
      cache: 'no-store',
    })
  } catch {
    throw new ApiError(0, NETWORK_MESSAGE)
  }
}

function firstMessage(body: Record<string, unknown>): string | null {
  if (typeof body.detail === 'string') {
    return body.detail
  }
  const general = body.non_field_errors
  if (Array.isArray(general) && typeof general[0] === 'string') {
    return general[0]
  }
  return null
}

function fieldErrorsOf(body: Record<string, unknown>): Record<string, string[]> {
  const errors: Record<string, string[]> = {}
  for (const [field, messages] of Object.entries(body)) {
    if (Array.isArray(messages)) {
      errors[field] = messages.map(String)
    }
  }
  return errors
}

function fallbackMessage(status: number): string {
  if (status >= 500) {
    return 'Serverul a dat o eroare. Încearcă din nou peste câteva secunde.'
  }
  return `Cererea n-a mers (cod ${status}). Încearcă din nou.`
}

async function errorFrom(response: Response): Promise<ApiError> {
  const retryHeader = response.headers.get('Retry-After')
  const retryAfter = retryHeader ? Number.parseInt(retryHeader, 10) : null
  const isJson = response.headers.get('Content-Type')?.includes('application/json')
  const body: Record<string, unknown> = isJson ? await response.json() : {}
  const fieldErrors = fieldErrorsOf(body)
  const message = firstMessage(body) ?? fallbackMessage(response.status)
  return new ApiError(response.status, message, fieldErrors, retryAfter)
}

async function readResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const error = await errorFrom(response)
    if (response.status === 429 && error.retryAfter !== null) {
      rateLimitListeners.forEach((listener) => listener(error.retryAfter ?? 0))
    }
    throw error
  }
  if (response.status === 204 || response.status === 205) {
    return undefined as T
  }
  return (await response.json()) as T
}

// Refresh tokens rotate and the old one is blacklisted, so parallel requests
// that hit 401 together must share one refresh call.
function refreshAccess(): Promise<boolean> {
  refreshInFlight ??= (async () => {
    const refresh = sessionStorage.getItem(REFRESH_KEY)
    if (refresh === null) {
      return false
    }
    const response = await send(
      '/api/auth/refresh/',
      { method: 'POST', body: JSON.stringify({ refresh }) },
      null,
    )
    if (response.status === 400 || response.status === 401) {
      clearTokens()
      return false
    }
    const tokens = await readResponse<{ access: string; refresh: string }>(response)
    saveTokens(tokens.access, tokens.refresh)
    return true
  })().finally(() => {
    refreshInFlight = null
  })
  return refreshInFlight
}

function endSession(): never {
  clearTokens()
  sessionEndListeners.forEach((listener) => listener())
  throw new ApiError(401, SESSION_EXPIRED_MESSAGE)
}

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  if (accessToken === null && !(await refreshAccess())) {
    endSession()
  }
  let response = await send(path, init, accessToken)
  if (response.status === 401) {
    if (!(await refreshAccess())) {
      endSession()
    }
    response = await send(path, init, accessToken)
  }
  return readResponse<T>(response)
}

export async function login(email: string, password: string): Promise<void> {
  const response = await send(
    '/api/auth/login/',
    { method: 'POST', body: JSON.stringify({ email, password }) },
    null,
  )
  const tokens = await readResponse<{ access: string; refresh: string }>(response)
  saveTokens(tokens.access, tokens.refresh)
}

export async function logout(): Promise<void> {
  try {
    if (accessToken === null) {
      await refreshAccess()
    }
    const refresh = sessionStorage.getItem(REFRESH_KEY)
    if (refresh !== null && accessToken !== null) {
      await send(
        '/api/auth/logout/',
        { method: 'POST', body: JSON.stringify({ refresh }) },
        accessToken,
      )
    }
  } catch (error) {
    // The local session is cleared below either way; an unreachable server
    // leaves a refresh token that expires on its own within a day.
    if (!(error instanceof ApiError)) {
      throw error
    }
  } finally {
    clearTokens()
  }
}
