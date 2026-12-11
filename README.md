# Cortex ContentStudio

An AI-powered, **multi-tenant** content studio for marketing teams. Each company registers its own organization (and becomes its owner), invites its own marketers and reviewers, and works in a private workspace that no other company can see. Marketers save **brand-voice profiles**, generate **blog articles, advertisement copy and social captions** in a chosen **tone**, edit them, send them through a **review and approval** workflow, **schedule** approved content on an internal **calendar**, and **export** it as TXT, PDF or DOCX.

**Stack:** React + TypeScript + Vite + Tailwind CSS · FastAPI + Pydantic + SQLAlchemy + Alembic · PostgreSQL · LangChain (`langchain-core`) + Groq (`langchain-groq` / `ChatGroq`)

Architecture: a modular monolith (one React app, one FastAPI app). It follows the supplied architecture document: Users → Interface (React) → AI Services (FastAPI) → Data and Models.

---

## 0. What changed in the multi-tenant upgrade

Existing features (brands, generation, editing, review, calendar, export, dashboard) and the UI design are unchanged. Added:

- **Organizations.** `/register` now creates an organization and its single **Owner**. Roles: Platform Admin, Organization Owner, Marketer, Reviewer.
- **Invitations.** Only the owner invites marketers/reviewers (token link, expiring, single use). Email goes through a small provider interface (SMTP, or disabled).
- **Isolation.** Every company-owned table carries `organization_id`; the organization always comes from the signed-in user on the server, never from the request.
- **Platform Admin area** (`/admin`): organizations, owner and employees (metadata only), status control, platform stats, audit log.
- **Manage Team** page (`/team`) for owners.
- Alembic migration `0002_multi_tenant_organizations` (migrates your existing data into one organization).

Decisions I made where your brief left room (please check they suit you):

1. **Owner = marketer + team management.** The owner can do everything a marketer can (brands, generation, calendar, export) plus manage the team. The owner does not review content. This keeps the migrated `marketer1@example.com` fully functional.
2. **Brands are shared inside an organization** (owner and marketers); drafts, calendar entries and exports stay private to their creator inside the organization. Reviewers see every submitted (non-draft) item of their own organization.
3. **Membership = the user row.** A user belongs to one organization (`users.organization_id`), so there is no separate memberships table. A person with two companies needs two email addresses.
4. **"Remove employee" = deactivate/reactivate.** Rows are referenced by content, reviews and exports, so deleting people would break history. Deactivated people cannot log in and existing tokens stop working at once.
5. **Suspended/deactivated organizations** are blocked on login and on every request (checked in the authentication dependency).
6. **Platform admins never see company content.** They only receive counts and people metadata. There is no "exceptional access" feature.

---

## 1. Verification status (read this first)

This project was written in a sandbox that had **no network access for installing packages** and no PostgreSQL server. Here is exactly what was and was not checked:

| Check | Status |
|---|---|
| Backend Python compiles; ruff finds no undefined names / unused imports (also after the multi-tenant changes) | Done |
| Pydantic request/response schemas (validation rules) exercised directly, incl. the new register / invitation schemas (no role field, extra fields rejected, owner not invitable) | Done |
| TXT / PDF / DOCX export builders run for real and the output files inspected | Done |
| Backend test suite (`pytest`), including the new tenant-isolation, invitation, team, admin and suspension tests | **Written, not executed** (FastAPI and SQLAlchemy could not be installed there) |
| Alembic migrations `0001` and `0002` against PostgreSQL (incl. the data migration of your existing rows) | **Not executed. Back up first (section 4, step 4)** |
| Real email sending through SMTP | **Not executed** |
| Real Groq generation | **Not executed** (no API key) |
| Frontend `npm install`, `npm run build`, `npm run lint` | **Not executed**. Only a partial type check with stubbed libraries was possible |
| The acceptance scenario and the new registration / invitation / admin screens in a browser | **Not executed** |

So expect that you may hit small fixes on first run. Section 8 lists the commands to verify everything yourself, and what to send back if something fails.

---

## 2. Prerequisites (Windows 11)

- **Python 3.11 or newer** (check: `python --version`)
- **Node.js 20 or newer** (check: `node --version`)
- **PostgreSQL 15 or newer** with `psql` available (check: `psql --version`)
- A **Groq API key** from https://console.groq.com/keys (free tier is enough)

---

## 3. Database setup (PostgreSQL)

Open PowerShell and create an empty database:

```powershell
psql -U postgres -c "CREATE DATABASE cortex_contentstudio;"
```

You will be asked for the `postgres` password you chose when installing PostgreSQL. Tables are created by the Alembic migration in step 4, not by hand.

---

## 4. Backend setup

Run these in **Terminal 1**, starting from the project folder.

```powershell
cd backend

# 1. Virtual environment
python -m venv .venv
# If activation is blocked by PowerShell policy, run this once first:
#   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1

# 2. Dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# 3. Configuration
Copy-Item .env.example .env
```

Now edit `backend\.env` (for example with `notepad .env`):

| Variable | What to put |
|---|---|
| `DATABASE_URL` | `postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/cortex_contentstudio` (URL-encode special characters in the password, e.g. `@` becomes `%40`) |
| `JWT_SECRET` | A long random string. Generate one: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `GROQ_API_KEY` | Your key from the Groq console |
| `GROQ_MODEL` | Leave the default (`openai/gpt-oss-120b`). See the note below |

> **Model note.** Groq announced that `llama-3.3-70b-versatile` would shut down on 2026-08-16 and recommended `openai/gpt-oss-120b` as a replacement, so that is the default. Groq changes its model list regularly. If generation fails with a "model" error, pick a current model from https://console.groq.com/docs/models and set `GROQ_MODEL`.

Then create the tables and start the API:

```powershell
# 4. Create / upgrade the database tables.
#    UPGRADING an existing install? Back up first (adjust user/db names), then migrate:
#      pg_dump -U postgres -d cortex_contentstudio -F c -f cortex_backup.dump
alembic upgrade head

# 5. Create your platform admin (there is no public admin sign-up). You will be asked for a password.
python -m app.cli create-platform-admin --name "Your Name" --email you@example.com

# 6. Start the API (http://localhost:8000)
uvicorn app.main:app --reload --port 8000
```

Check it: open http://localhost:8000/health (should show `{"status":"ok"}`) and the interactive API docs at http://localhost:8000/docs.

On startup the API loads the prompt templates from `app/templates/*.txt` into the `prompt_templates` table. If it cannot reach the database it stops with a message that tells you to check PostgreSQL, `DATABASE_URL` and `alembic upgrade head`.

---

## 5. Frontend setup

Run these in **Terminal 2** (leave the backend running in Terminal 1).

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

The frontend talks to `http://localhost:8000/api/v1` by default. To change that, copy `.env.example` to `.env` and edit `VITE_API_BASE_URL`. If you run the frontend on another port or host, add that origin to `CORS_ORIGINS` in `backend\.env` and restart the API.

---

## 6. Try the full workflow

Use two browser profiles (or one normal and one private window) so both users stay signed in.

1. **Window A:** *Create an organization* (name, industry, your details). You become the **Owner**. Open **Manage Team** → *Invite team member* → a **Content Reviewer** (use a second email). If SMTP is not configured the dialog says so and shows the link: copy it.
2. **Brand Voice → New brand:** `TechPro`, Industry `Technology`, Voice `Professional`, Personality `Friendly`, Audience `Students`, Style `Simple and informative`, Preferred `innovative, reliable`, Avoid `cheap, outdated`.
3. **AI Content Studio:** brand `TechPro`, type **Blog**, tone **Informative**, topic `Benefits of Artificial Intelligence` → **Generate content**. The draft appears in the editor and is saved in PostgreSQL.
4. Edit the text, then **Submit for review**.
5. **Window B:** open the invitation link, set a password → **Review Queue** → open the item → **Approve** (or *Request revision* with feedback).
6. **Window A:** open the content → **Schedule on calendar** (or use **Content Calendar**), then export as **PDF / DOCX / TXT**.
7. Check the **Dashboard**: every number comes from the database.

---

## 7. Roles, workflow and rules

| | Platform Admin | Owner | Marketer | Content Reviewer |
|---|---|---|---|---|
| Organizations, owner, employees (metadata) | All | Own | No | No |
| Activate / suspend organizations, platform stats, audit log | Yes | No | No | No |
| Invite / deactivate employees, team stats | No | Own organization | No | No |
| Brand profiles | No access | Own organization | Own organization | No access |
| Generate content | No | Yes | Yes | No |
| Edit drafts / submit for review | No | Own drafts | Own drafts | Never |
| View content | No access | Own content | Own content | All submitted content of own organization (never `DRAFT`) |
| Approve / request revision | No | No | No | Yes (feedback required for revisions) |
| Calendar and export | No | Own approved content | Own approved content | No access |

**Statuses:** `DRAFT` → `IN_REVIEW` → `APPROVED` or `REVISION_REQUESTED` (→ edit → resubmit) → `SCHEDULED` (cancel returns it to `APPROVED`).

All of this is enforced in the FastAPI backend. The React navigation only hides links as a convenience. The original AI text (`generated_content`) is never modified; edits go to `final_content`.

Scheduled content can still be exported (it was approved). Scheduling is internal only: nothing is published to social networks.

### Main API endpoints (`/api/v1`)

`POST /auth/register` (creates organization + owner), `POST /auth/login`, `GET /auth/me` · `POST /invitations/lookup`, `POST /invitations/accept` (public, token) · `GET /team`, `POST /team/invitations`, `POST /team/invitations/{id}/resend`, `DELETE /team/invitations/{id}`, `POST /team/members/{id}/deactivate|reactivate` (owner) · `GET /admin/stats`, `GET /admin/organizations`, `GET /admin/organizations/{id}`, `PATCH /admin/organizations/{id}/status`, `GET /admin/audit-logs` (platform admin) · `GET/POST /brands`, `GET/PATCH/DELETE /brands/{id}` · `GET /templates` · `POST /content/generate` · `GET /content`, `GET/PATCH /content/{id}` · `POST /content/{id}/submit-review` · `GET /reviews/pending`, `GET /content/{id}/reviews`, `POST /content/{id}/review` · `POST/GET /calendar`, `PATCH/DELETE /calendar/{id}` · `POST /exports`, `GET /exports/{id}/download` · `GET /dashboard`. See http://localhost:8000/docs for details.

### How a generation works

`POST /content/generate` → check the brand belongs to you → load the active prompt template for the content type from PostgreSQL → `PromptEngine` builds a LangChain `ChatPromptTemplate` (shared system rules + the template) filled with brand profile, tone, topic and options → `GroqAdapter` runs an LCEL chain `prompt | ChatGroq | StrOutputParser` → the result is saved as a draft. If the provider fails, you get a clear error (missing key 503, rate limit 429, timeout 504, other provider error 502) and **nothing is saved**. To add another provider, write another subclass of `LLMAdapter` in `services/llm_adapter.py` and return it from `get_llm_adapter`.

### Project layout

```text
backend/
  app/
    main.py, config.py
    api/routes/       thin HTTP layer (auth, brands, generation, drafts, reviews, calendar, exports, dashboard)
    services/         business rules (prompt_engine, llm_adapter, generation, draft, review, calendar, export, ...)
    repositories/     database queries
    models/ schemas/  SQLAlchemy tables / Pydantic request and response models
    core/             security (bcrypt, JWT), dependencies (auth, roles), errors, enums
    templates/        system.txt, blog.txt, advertisement.txt, caption.txt (editable prompts)
    storage/exports/  generated export files
  alembic/            migrations
  tests/              pytest suite
frontend/src/
  pages/              Dashboard, ContentStudio, BrandVoice, ContentLibrary, ContentEditor, ReviewQueue, ContentCalendar, Settings, Login, Register
  components/ layouts/ app/ hooks/ services/api.ts types/ lib/
```

**Editing prompts:** change a file in `backend/app/templates/` and restart the API. A new template *version* is stored and activated; old drafts keep pointing at the version that produced them. Templates may only use the variables already supplied by `PromptEngine.build_variables`.

---

## 8. Tests and verification commands

**Backend** (Terminal 1, virtual environment active, from `backend`):

```powershell
pytest
```

The tests use an in-memory SQLite database and a fake LLM, so they need neither PostgreSQL nor a Groq key. They cover authentication, role permissions, brand CRUD, prompt construction, mocked generation (including provider errors), draft and review transitions, scheduling rules, exports and dashboard figures.

**Frontend** (from `frontend`):

```powershell
npm run typecheck
npm run lint
npm run build
```

If any of these fail, copy the first error message; they are usually small version-compatibility fixes.

---

## 9. Security notes

- Passwords are hashed with bcrypt; only hashes are stored. Passwords: 8-72 characters, letters and numbers.
- JWT access tokens (default 8 hours); `JWT_SECRET` must be at least 32 characters or the app will not start.
- Secrets (`DATABASE_URL`, `JWT_SECRET`, `GROQ_API_KEY`) live only in `backend/.env`, which is git-ignored. The Groq key is never sent to the browser.
- **Tenant isolation:** the organization is read from the signed-in user on the server and is part of every lookup by id (`WHERE id = ? AND organization_id = ?`). Another company's records answer `404`, so ids cannot be probed. A client-supplied `organization_id` is never used. Inside an organization, drafts, calendar entries and exports are private to their creator.
- **Invitations:** 256-bit random token, only its SHA-256 hash is stored, it expires, works once (row lock on accept) and fixes email, organization and role. Accepting cannot choose a role.
- **Registration:** the public endpoint rejects any `role` field; it always creates an owner of a new organization in one transaction. Platform admins exist only through `python -m app.cli create-platform-admin` (no hardcoded credentials; password typed at runtime or from `PLATFORM_ADMIN_PASSWORD` for that one command). Admin actions are written to `audit_logs`.
- Suspended/deactivated organizations and deactivated users are rejected on login and on every request.
- Export downloads use a server-generated random file key, are limited to the owner, and the resolved path must stay inside the export folder.
- CORS only allows the origins in `CORS_ORIGINS`. All inputs are validated with Pydantic. LIKE wildcards in library search are escaped.

## 10. Known limitations and next steps

This is a solid starting point, **not a hardened production system**. Before real use, consider:

- **No rate limiting or login throttling**, no password reset, no email verification.
- The JWT is kept in `localStorage`, which is simple but exposed if the site ever has an XSS bug. HttpOnly cookies are the safer alternative.
- Prompt templates are edited as files, not in the UI and are shared by all organizations.
- Organization registration is open to anyone (no email verification or CAPTCHA); the invitee's email is only "verified" in the sense that the link was delivered to it. Set `ALLOW_REGISTRATION=false` to close it.
- One account belongs to one organization. There is no ownership transfer, organization deletion or self-service password reset yet.
- Employees are deactivated, not deleted.
- The migration picks `marketer1@example.com` (or, failing that, the earliest marketer) as owner and stops with a message if it finds users without a marketer or duplicate brand names; it cannot be tested against your data here.
- Email is sent synchronously through SMTP (15 s timeout); there is no retry queue.
- Export files accumulate on disk; there is no cleanup job or object storage.
- **PDF export drops emoji and non-Latin scripts** (built-in PDF fonts). TXT and DOCX keep them.
- The database session stays open while waiting for the LLM (up to the timeout). Fine for small teams; for high load, release the connection before the provider call.
- The automated tests run on SQLite; PostgreSQL-specific behaviour (row locks, partial unique index) is not covered. There are no frontend automated tests and no CI pipeline.
- The calendar's content picker lists up to 100 approved items.
- Single-process deployment only; no Docker setup is included.
