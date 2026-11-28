# ResolveAI — Frontend Status

**Last updated:** 2026-11-28  
**Branch:** `feature/frontend`  
**Owner:** Frontend Engineer

---

## ✅ Completed

### Phase 1 — Repository setup
- [x] Git repository initialised with `main` branch
- [x] Root project structure: `frontend/`, `backend/`, `docs/`
- [x] `.gitignore` and `.env.example`

### Phase 2 — Frontend foundation 
- [x] Next.js 16 App Router with TypeScript strict mode
- [x] Tailwind CSS 4
- [x] Dependency installation: Zod, React Hook Form, TanStack Query, CVA, Lucide

### Phase 2b — Architecture and design system
- [x] Centralised API client (`src/lib/api.ts`) — all API calls in one module
- [x] Shared types (`src/types/index.ts`) — mirrors API contract from `docs/API.md`
- [x] Zod validation schemas (`src/lib/schemas.ts`)
- [x] Mock fixtures isolated in `src/lib/mocks.ts` (gated by `NEXT_PUBLIC_USE_MOCKS`)
- [x] Auth context and session management
- [x] Route guards: `AuthGuard` and `GuestGuard`
- [x] UI primitives: Button, Input, Textarea, Select, Badge, Card, Alert, LoadingSpinner
- [x] Layout components: AppNav (sidebar + mobile drawer), PublicNav, PublicFooter
- [x] TanStack Query provider

### Phase 2c — Landing page
- [x] Redesigned public homepage (`/`) with two-column hero, realistic product preview, value proposition, 5-step how-it-works, capabilities, trust & transparency, benefit statement, FAQ accordion, and final CTA
- [x] Updated `PublicNav` with responsive mobile drawer, Escape-to-close, and indigo/neutral design tokens
- [x] Updated `PublicFooter` with structured navigation and legal disclaimer (not a law firm)
- [x] No unsupported outcome claims

### Phase 3 — Authentication
- [x] Login page with form validation
- [x] Register page with consent notice
- [x] Session-based auth via cookie (`credentials: "include"`)
- [x] Session expiry handling via `AuthGuard`
- [x] Protected app layout

### Phase 4 — Case management
- [x] Dashboard with stats, recent cases, quick create
- [x] Cases list with search
- [x] New case form (full field set from API contract)
- [x] Case detail overview with sub-navigation
- [x] Case layout with tab navigation

### Phase 5 — Document management
- [x] Drag-and-drop + click upload
- [x] File type and size validation (PDF, JPEG, PNG, TXT — 25 MB)
- [x] Signed URL upload flow (intent → upload → complete)
- [x] Processing status polling
- [x] Document list with status badges
- [x] Document deletion

### Phase 6 — Evidence and timeline
- [x] Extracted facts with review status
- [x] Confirm / reject fact UI
- [x] Fact review mutation with API call
- [x] Chronological timeline view
- [x] Event origin labelling (AI-extracted vs user-entered)
- [x] Date precision display

### Phase 7 — AI analysis
- [x] Start analysis button
- [x] Status polling (queued → running → succeeded/failed)
- [x] Finding cards with claim type badges
- [x] Uncertainty and counter-point display
- [x] Legal disclaimer prominently shown

### Phase 8 — Complaint drafts
- [x] Draft type selection
- [x] In-browser editable textarea
- [x] Copy-to-clipboard
- [x] Save edits (PATCH /drafts/{id})
- [x] Review-before-use disclaimer

---

## 🚧 In Progress

- Breadcrumb active state (requires client-side `usePathname` in layout)
- Case edit form (PATCH /cases/{id})
- Timeline manual event entry form

---

## 📋 Pending

- Phase 9: Backend integration and end-to-end testing
  - Coordinate auth endpoint shape with backend developer
  - Verify exact error envelope format
  - Test file upload flow with real signed URLs
- Phase 10: Responsive refinement and accessibility audit
  - Keyboard navigation check
  - Screen reader labels
  - Mobile layout testing
- Password reset flow (pending backend endpoint confirmation)
- Export flow (case_summary, evidence_index)
- Pagination on cases list
- Toast/notification system for mutations
- 404 and error boundary pages

---

## 🔗 API Dependencies

| Endpoint group | Status | Notes |
|---|---|---|
| `POST /auth/register` | ⏳ Waiting | Need exact request/response shape |
| `POST /auth/login` | ⏳ Waiting | Cookie vs bearer token TBD |
| `GET /auth/me` | ⏳ Waiting | — |
| `POST /auth/logout` | ⏳ Waiting | — |
| `GET /cases` | ⏳ Waiting | Confirm pagination format |
| `POST /cases` | ⏳ Waiting | — |
| `GET /cases/{id}` | ⏳ Waiting | — |
| `PATCH /cases/{id}` | ⏳ Waiting | — |
| `POST /cases/{id}/documents/upload-intents` | ⏳ Waiting | Confirm signed URL flow |
| `POST /cases/{id}/documents/{id}/complete` | ⏳ Waiting | — |
| `GET /cases/{id}/facts` | ⏳ Waiting | — |
| `PATCH /cases/{id}/facts/{id}` | ⏳ Waiting | — |
| `GET /cases/{id}/timeline` | ⏳ Waiting | — |
| `POST /cases/{id}/analyses` | ⏳ Waiting | — |
| `GET /cases/{id}/analyses/{id}` | ⏳ Waiting | — |
| `POST /cases/{id}/drafts` | ⏳ Waiting | — |
| `PATCH /cases/{id}/drafts/{id}` | ⏳ Waiting | — |

All frontend code uses mocks when `NEXT_PUBLIC_USE_MOCKS=true`. Each mock is in `src/lib/mocks.ts` and gated behind the env flag — never hardcoded into production paths.

---

## ⚠️ Known Issues

- Case layout tab highlighting requires client-side detection (layout is server component); tabs render but do not show active state via CSS without a workaround
- `LayoutProps<"/">` type from Next.js 16 — if the generated type conflicts, update to `{ children: React.ReactNode }` 
- Mock analysis ID is hardcoded for dev; production flow needs real analysis ID from query string or case API response

---

## 🤝 Coordination Needed

1. **Auth mechanism:** confirm whether backend uses session cookies (preferred) or bearer tokens. Frontend uses `credentials: "include"` for cookies.
2. **Auth endpoints:** confirm `/auth/register`, `/auth/login`, `/auth/logout`, `/auth/me` path.
3. **Error envelope:** frontend expects `{ error: { code, message, request_id, details } }`.
4. **Upload flow:** frontend implements intent → PUT to signed URL → complete. Confirm storage provider and signed URL expiry.
5. **Analysis polling:** frontend polls `/cases/{id}/analyses/{analysisId}` every 3s. Confirm acceptable polling strategy or whether backend supports SSE/WebSocket.

