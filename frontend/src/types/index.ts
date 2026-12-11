// Types mirror the FastAPI response schemas.

export type Role = 'platform_admin' | 'owner' | 'marketer' | 'reviewer'
export type OrganizationStatus = 'active' | 'suspended' | 'deactivated'
export type InvitationStatus = 'pending' | 'accepted' | 'revoked' | 'expired'
export type ContentType = 'blog' | 'advertisement' | 'caption'
export type Tone =
  | 'professional'
  | 'friendly'
  | 'formal'
  | 'persuasive'
  | 'informative'
  | 'creative'
  | 'humorous'
export type DraftStatus = 'DRAFT' | 'IN_REVIEW' | 'REVISION_REQUESTED' | 'APPROVED' | 'SCHEDULED'
export type ReviewDecision = 'APPROVED' | 'REVISION_REQUESTED'
export type ExportFormat = 'txt' | 'pdf' | 'docx'
export type HashtagPreference = 'none' | 'few' | 'many'

export interface User {
  id: number
  name: string
  email: string
  role: Role
  organization_id: number | null
  organization_name: string | null
  created_at: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
  user: User
}

export interface BrandInput {
  brand_name: string
  industry: string
  description: string
  brand_voice: string
  personality: string
  target_audience: string
  writing_style: string
  preferred_words: string
  avoided_words: string
}

export interface Brand extends BrandInput {
  id: number
  owner_id: number
  created_at: string
  updated_at: string
}

export interface DraftSummary {
  id: number
  title: string
  content_type: ContentType
  tone: Tone
  status: DraftStatus
  brand_id: number
  brand_name: string
  creator_id: number
  creator_name: string
  excerpt: string
  created_at: string
  updated_at: string
  submitted_at: string | null
}

export interface Draft extends DraftSummary {
  topic: string
  template_id: number | null
  generation_options: Record<string, string | number | null>
  generated_content: string
  final_content: string
}

export interface DraftList {
  items: DraftSummary[]
  total: number
  page: number
  page_size: number
}

export interface ReviewRecord {
  id: number
  draft_id: number
  reviewer_id: number
  reviewer_name: string
  decision: ReviewDecision
  feedback: string
  reviewed_at: string
}

export interface ReviewResult {
  draft: Draft
  review: ReviewRecord
}

export interface CalendarEvent {
  id: number
  draft_id: number
  scheduled_at: string
  status: 'SCHEDULED' | 'CANCELLED'
  draft_title: string
  content_type: ContentType
  brand_name: string
  draft_status: DraftStatus
  created_at: string
  updated_at: string
}

export interface ExportRecord {
  id: number
  draft_id: number
  file_format: ExportFormat
  file_name: string
  exported_at: string
}

export interface Dashboard {
  role: Role
  stats: Record<string, number>
  recent_content: DraftSummary[]
  upcoming_schedules: CalendarEvent[]
  pending_reviews: DraftSummary[]
}

export interface GeneratePayload {
  brand_id: number
  content_type: ContentType
  tone: Tone
  topic: string
  product_description?: string
  audience?: string
  additional_instructions?: string
  word_count?: number
  keywords?: string
  objective?: string
  platform?: string
  call_to_action?: string
  hashtag_preference?: HashtagPreference
}

// ---- multi-tenant additions ----

export interface Organization {
  id: number
  name: string
  industry: string
  status: OrganizationStatus
  created_at: string
}

export interface Member {
  id: number
  name: string
  email: string
  role: Role
  is_active: boolean
  created_at: string
}

export interface Invitation {
  id: number
  email: string
  role: Role
  status: InvitationStatus
  expires_at: string
  created_at: string
  accepted_at: string | null
}

export interface InvitationCreated {
  invitation: Invitation
  invite_link: string
  email_sent: boolean
  email_error: string | null
}

export interface InvitationLookup {
  organization_name: string
  email: string
  role: Role
  expires_at: string
}

export interface TeamStats {
  members: number
  owners: number
  marketers: number
  reviewers: number
  pending_invitations: number
  brands: number
  content_items: number
}

export interface Team {
  organization: Organization
  members: Member[]
  invitations: Invitation[]
  stats: TeamStats
}

export interface AdminStats {
  organizations_total: number
  organizations_by_status: Record<string, number>
  users_total: number
  owners: number
  marketers: number
  reviewers: number
  content_total: number
  pending_invitations: number
}

export interface AdminOrganizationSummary extends Organization {
  owner_name: string | null
  owner_email: string | null
  member_count: number
}

export interface AdminOrganizationList {
  items: AdminOrganizationSummary[]
  total: number
  page: number
  page_size: number
}

export interface AdminOrganizationDetail {
  organization: Organization
  owner: Member | null
  members: Member[]
  counts: Record<string, number>
}

export interface AuditLogEntry {
  id: number
  actor_id: number | null
  action: string
  target_type: string
  target_id: number | null
  organization_id: number | null
  details: Record<string, unknown>
  created_at: string
}
