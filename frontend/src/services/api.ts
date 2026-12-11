import type {
  AdminOrganizationDetail,
  AdminOrganizationList,
  AdminStats,
  AuditLogEntry,
  Brand,
  BrandInput,
  CalendarEvent,
  Dashboard,
  Draft,
  DraftList,
  ExportFormat,
  ExportRecord,
  GeneratePayload,
  InvitationCreated,
  InvitationLookup,
  Member,
  OrganizationStatus,
  ReviewDecision,
  ReviewRecord,
  ReviewResult,
  Role,
  Team,
  TokenResponse,
  User,
} from '../types'

export const API_BASE_URL: string =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, '') ?? 'http://localhost:8000/api/v1'

const TOKEN_KEY = 'cortex_token'

export const tokenStore = {
  get: (): string | null => {
    try {
      return localStorage.getItem(TOKEN_KEY)
    } catch {
      return null
    }
  },
  set: (token: string): void => {
    try {
      localStorage.setItem(TOKEN_KEY, token)
    } catch {
      /* storage unavailable: the session just will not survive a reload */
    }
  },
  clear: (): void => {
    try {
      localStorage.removeItem(TOKEN_KEY)
    } catch {
      /* ignore */
    }
  },
}

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

let unauthorizedHandler: (() => void) | null = null

/** AuthContext registers a callback so an expired token logs the user out everywhere. */
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler
}

type Query = Record<string, string | number | boolean | null | undefined>

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE'
  body?: unknown
  query?: Query
  /** Login/register have no token yet, and a 401 there means "wrong credentials", not "expired session". */
  public?: boolean
}

function buildUrl(path: string, query?: Query): string {
  const url = new URL(`${API_BASE_URL}${path}`, window.location.origin)
  if (query) {
    for (const [key, value] of Object.entries(query)) {
      if (value !== undefined && value !== null && value !== '') url.searchParams.set(key, String(value))
    }
  }
  return url.toString()
}

/** FastAPI returns `detail` as a string, or as a list of validation problems (422). */
function extractMessage(payload: unknown, fallback: string): string {
  if (payload && typeof payload === 'object' && 'detail' in payload) {
    const detail = (payload as { detail: unknown }).detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      const messages = detail
        .map((item) => {
          if (item && typeof item === 'object' && 'msg' in item) {
            const { msg, loc } = item as { msg: string; loc?: Array<string | number> }
            const field = Array.isArray(loc) ? loc.filter((p) => p !== 'body').join('.') : ''
            const cleaned = msg.replace(/^Value error, /, '')
            return field ? `${field}: ${cleaned}` : cleaned
          }
          return null
        })
        .filter((m): m is string => Boolean(m))
      if (messages.length) return messages.join('; ')
    }
  }
  return fallback
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' }
  const token = tokenStore.get()
  if (token && !options.public) headers.Authorization = `Bearer ${token}`
  if (options.body !== undefined) headers['Content-Type'] = 'application/json'

  let response: Response
  try {
    response = await fetch(buildUrl(path, options.query), {
      method: options.method ?? 'GET',
      headers,
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
    })
  } catch {
    throw new ApiError(0, 'Cannot reach the server. Check that the backend is running and try again.')
  }

  if (response.status === 204) return undefined as T

  let payload: unknown = null
  try {
    payload = await response.json()
  } catch {
    /* non-JSON body */
  }

  if (!response.ok) {
    if (response.status === 401 && !options.public) unauthorizedHandler?.()
    throw new ApiError(response.status, extractMessage(payload, `Request failed (${response.status})`))
  }
  return payload as T
}

export const api = {
  // ---- auth ----
  register: (data: {
    name: string
    email: string
    password: string
    organization_name: string
    organization_industry: string
  }) =>
    request<TokenResponse>('/auth/register', { method: 'POST', body: data, public: true }),
  login: (data: { email: string; password: string }) =>
    request<TokenResponse>('/auth/login', { method: 'POST', body: data, public: true }),
  me: () => request<User>('/auth/me'),
    changePassword: (data: {
    current_password: string
    new_password: string
    confirm_password: string
  }) =>
    request<{ message: string }>('/auth/change-password', {
      method: 'POST',
      body: data,
    }),

  // ---- invitations (public: the secret token is the credential) ----
  lookupInvitation: (token: string) =>
    request<InvitationLookup>('/invitations/lookup', { method: 'POST', body: { token }, public: true }),
  acceptInvitation: (data: { token: string; name: string; password: string }) =>
    request<TokenResponse>('/invitations/accept', { method: 'POST', body: data, public: true }),

  // ---- team (organization owner) ----
  getTeam: () => request<Team>('/team'),
  invite: (data: { email: string; role: Role }) =>
    request<InvitationCreated>('/team/invitations', { method: 'POST', body: data }),
  resendInvitation: (id: number) => request<InvitationCreated>(`/team/invitations/${id}/resend`, { method: 'POST' }),
  revokeInvitation: (id: number) => request<void>(`/team/invitations/${id}`, { method: 'DELETE' }),
  deactivateMember: (id: number) => request<Member>(`/team/members/${id}/deactivate`, { method: 'POST' }),
  reactivateMember: (id: number) => request<Member>(`/team/members/${id}/reactivate`, { method: 'POST' }),

  // ---- platform admin ----
  adminStats: () => request<AdminStats>('/admin/stats'),
  adminOrganizations: (query: { search?: string; status?: string; page?: number; page_size?: number }) =>
    request<AdminOrganizationList>('/admin/organizations', { query }),
  adminOrganization: (id: number) => request<AdminOrganizationDetail>(`/admin/organizations/${id}`),
  adminSetOrganizationStatus: (id: number, status: OrganizationStatus, reason: string) =>
    request<AdminOrganizationDetail>(`/admin/organizations/${id}/status`, { method: 'PATCH', body: { status, reason } }),
  adminAuditLogs: (limit = 30) => request<AuditLogEntry[]>('/admin/audit-logs', { query: { limit } }),

  // ---- brands ----
  listBrands: () => request<Brand[]>('/brands'),
  createBrand: (data: BrandInput) => request<Brand>('/brands', { method: 'POST', body: data }),
  updateBrand: (id: number, data: Partial<BrandInput>) =>
    request<Brand>(`/brands/${id}`, { method: 'PATCH', body: data }),
  deleteBrand: (id: number) => request<void>(`/brands/${id}`, { method: 'DELETE' }),

  // ---- content ----
  generate: (data: GeneratePayload) => request<Draft>('/content/generate', { method: 'POST', body: data }),
  listContent: (query: {
    search?: string
    content_type?: string
    status?: string
    page?: number
    page_size?: number
  }) => request<DraftList>('/content', { query }),
  getContent: (id: number) => request<Draft>(`/content/${id}`),
  updateContent: (id: number, data: { title?: string; final_content?: string }) =>
    request<Draft>(`/content/${id}`, { method: 'PATCH', body: data }),
  submitForReview: (id: number) => request<Draft>(`/content/${id}/submit-review`, { method: 'POST' }),

  // ---- reviews ----
  pendingReviews: (page = 1, page_size = 20) => request<DraftList>('/reviews/pending', { query: { page, page_size } }),
  reviewHistory: (id: number) => request<ReviewRecord[]>(`/content/${id}/reviews`),
  review: (id: number, decision: ReviewDecision, feedback: string) =>
    request<ReviewResult>(`/content/${id}/review`, { method: 'POST', body: { decision, feedback } }),

  // ---- calendar ----
  listCalendar: (startIso: string, endIso: string) =>
    request<CalendarEvent[]>('/calendar', { query: { start: startIso, end: endIso } }),
  schedule: (draft_id: number, scheduled_at: string) =>
    request<CalendarEvent>('/calendar', { method: 'POST', body: { draft_id, scheduled_at } }),
  reschedule: (eventId: number, scheduled_at: string) =>
    request<CalendarEvent>(`/calendar/${eventId}`, { method: 'PATCH', body: { scheduled_at } }),
  cancelSchedule: (eventId: number) => request<void>(`/calendar/${eventId}`, { method: 'DELETE' }),

  // ---- exports ----
  createExport: (draft_id: number, file_format: ExportFormat) =>
    request<ExportRecord>('/exports', { method: 'POST', body: { draft_id, file_format } }),

  // ---- dashboard ----
  dashboard: () => request<Dashboard>('/dashboard'),
}

/** Downloads an export. A plain link cannot send the Authorization header, so the file is
 *  fetched with fetch() and handed to the browser as a blob. */
export async function downloadExport(record: ExportRecord): Promise<void> {
  const token = tokenStore.get()
  let response: Response
  try {
    response = await fetch(buildUrl(`/exports/${record.id}/download`), {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
  } catch {
    throw new ApiError(0, 'Cannot reach the server. Check that the backend is running and try again.')
  }
  if (!response.ok) {
    let payload: unknown = null
    try {
      payload = await response.json()
    } catch {
      /* ignore */
    }
    throw new ApiError(response.status, extractMessage(payload, 'The download failed'))
  }
  const blob = await response.blob()
  const objectUrl = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = objectUrl
  link.download = record.file_name
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(objectUrl)
}

/** Backend root (for the /health check on the Settings page). */
export const API_HEALTH_URL = API_BASE_URL.replace(/\/api\/v1$/, '') + '/health'
