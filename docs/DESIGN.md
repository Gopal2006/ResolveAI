# ResolveAI — Product UI/UX Design Specification

> **Last implementation audit:** 2026-11-29
> This document was updated to include every concrete, implemented design decision in the codebase. The *Implemented* callouts below represent final, committed decisions — not aspirational recommendations.

---

> **Purpose:** This document defines the product experience, visual language, interaction patterns, information architecture, and frontend quality bar for ResolveAI. It is the design source of truth for the frontend.
>
> **Product:** ResolveAI — an AI-assisted consumer-rights guidance and complaint-preparation platform.
>
> **Primary principle:** Make a difficult consumer problem feel understandable and manageable. Every screen should help the user understand where they are, what the system knows, what remains uncertain, and what they can do next.

---

## 1. Product experience principles

ResolveAI is not a generic AI chatbot, legal-services marketplace, or analytics dashboard. It helps people organise a consumer issue, understand relevant information, review evidence, and prepare practical next steps.

Design every experience around these principles:

1. **Clarity before cleverness.** Use familiar language, visible progress, and predictable controls. Do not make users learn legal terminology or product-specific concepts.
2. **One primary action per screen.** Make the next useful step obvious. Secondary actions should not compete visually.
3. **Progressive disclosure.** Show only what is needed now. Put advanced details, technical metadata, and less common actions behind clearly labelled expansion controls.
4. **Evidence before conclusions.** Make it easy to inspect which user-provided facts, documents, and authoritative sources support an AI-generated finding.
5. **Honest system states.** Distinguish uploaded, processing, processed, analysed, failed, and user-reviewed content. Never imply that an operation succeeded when it has not.
6. **User remains in control.** Explain consequential actions, allow review and correction, and ask for confirmation before deletion or submission.
7. **Calm and trustworthy.** Avoid alarmist language, legal intimidation, fake urgency, exaggerated AI claims, and decorative visual noise.
8. **Accessible by default.** Design for keyboard use, screen readers, low-vision users, small screens, and people unfamiliar with digital legal services.
9. **Useful, not feature-heavy.** Do not add a screen, card, metric, chart, menu item, or interaction unless it helps a real user complete a real task.
10. **No false legal certainty.** ResolveAI provides information and assistance, not a guarantee of legal outcomes or a substitute for qualified legal advice.

### The core user questions

At any point, the interface should make these questions easy to answer:

- What is happening with my complaint?
- What information or documents have I provided?
- What has ResolveAI found, and what evidence supports it?
- What is uncertain or missing?
- What can I do next?

---

## 2. Users and primary jobs

Assume many users:
- have never filed a consumer complaint;
- do not know the relevant law or formal process;
- may have incomplete, scattered, or poorly organised evidence;
- may be anxious, frustrated, or unfamiliar with technical language;
- primarily use a mobile phone;
- need practical guidance more than complex dashboards.

### Primary jobs to support

1. Explain a consumer problem in ordinary language.
2. Add purchase, seller, product/service, and attempted-resolution details.
3. Upload and organise relevant evidence.
4. Understand a structured analysis with traceable sources.
5. Identify missing information and practical next steps.
6. Prepare a clear communication or complaint draft.
7. Keep track of the case and return to it later.

Do not assume every user wants to file a formal complaint. Some only want to understand their rights or prepare a message to the seller.

---

## 3. Information architecture and navigation

Keep the product navigation small. Avoid exposing every feature as a top-level destination.

### Public website

Recommended public routes, subject to the existing product scope:

- `/` — Home
- `/how-it-works` — Process explanation
- `/about` — About ResolveAI
- `/faq` — Frequently asked questions
- `/privacy` — Privacy policy
- `/terms` — Terms
- `/login` and `/register` — Authentication

Do not create thin pages just to increase route count. If a page has no meaningful content, keep it out of the navigation until it is ready.

### Authenticated application

Recommended primary navigation:

| Navigation item | Purpose |
|---|---|
| **Home** | Overview and resume-work entry point |
| **My cases** | List and manage the user's complaints |
| **New complaint** | Start the guided intake flow; visually prominent |
| **Help** | Guidance, FAQs, and support |

Within a case, use contextual tabs or sections rather than adding every case feature to the global sidebar:

- Overview
- Documents
- Analysis
- Action plan / Drafts
- Activity

Only show tabs that are supported by the current case and product implementation.

### Desktop application shell

- Use a restrained left sidebar, approximately **240–256 px** wide when expanded.
- Allow the sidebar to collapse to an icon rail only if the existing app genuinely benefits from it.
- Place the ResolveAI wordmark at the top.
- Put the primary **New complaint** action near the top of the sidebar or in the page header. Do not duplicate it in multiple prominent places.
- Keep the user's profile, settings, and sign-out at the bottom of the sidebar or in a compact account menu.
- Use a compact top header for breadcrumbs/page context and genuinely useful actions.
- Main content should have a comfortable maximum reading width. Do not stretch paragraphs and legal explanations across an ultrawide screen.
- Avoid a second global navigation bar unless a real information-architecture need is demonstrated.

### Mobile navigation

- Do not shrink the desktop sidebar into a tiny horizontal menu.
- Use a compact top bar with the ResolveAI mark and a menu button.
- Use a simple mobile navigation drawer for secondary destinations.
- Consider a bottom navigation bar only for a small set of frequent destinations (for example Home, My cases, New). Do not create competing top and bottom navigation systems.
- Make the New complaint action easy to find without covering content.
- Keep important actions reachable with one hand where practical.

### Navigation behaviour

- The current location must be visually clear.
- Preserve a user's place when navigating back from a case detail or document.
- Use breadcrumbs on deeper desktop pages, but avoid redundant breadcrumbs on simple mobile screens.
- Use plain, familiar labels. Prefer “My cases” over “Case management”, “Documents” over “Evidence repository”, and “Next steps” over “Remediation workflow”.

---

---

## 15. Implemented Design Decisions (source of truth)

This section documents every concrete decision that is in the live codebase. All entries here supersede the general guidance above.

---

### 15.1 Tech stack

| Concern | Choice | Location |
|---|---|---|
| Framework | Next.js 16 (App Router, Turbopack) | `frontend/` |
| Language | TypeScript 5 (strict) | `tsconfig.json` |
| Styling | Tailwind CSS v4 | `globals.css`, component files |
| State/data fetching | TanStack React Query v5 | `QueryProvider` |
| Form handling | React Hook Form + Zod | `lib/schemas.ts` |
| Animation / class utilities | `class-variance-authority`, `clsx`, `tailwind-merge` | `lib/utils.ts` |
| Package manager | pnpm | `packageManager: pnpm@12.15.0` |

---

### 15.2 Colour tokens — implemented

Defined as CSS custom properties in `globals.css` and used consistently across all components:

```css
--background:        #F8FAFC   /* App canvas */
--surface:           #FFFFFF   /* Cards, panels, menus */
--surface-muted:     #F1F5F9   /* Subtle secondary surfaces */
--foreground:        #111827   /* Main text */
--muted-foreground:  #64748B   /* Supporting text */
--border:            #E2E8F0   /* Dividers and outlines */
--primary:           #3730A3   /* Indigo — primary actions, active states */
--primary-hover:     #312E81   /* Indigo dark — hover */
--primary-soft:      #EEF2FF   /* Indigo tint — subtle selected/active bg */
--success:           #15803D   /* Green — completed / success */
--warning:           #B45309   /* Amber — attention required */
--danger:            #B91C1C   /* Red — destructive / error */
--info:              #0369A1   /* Blue — informational state */
```

**Additional hardcoded values** (used inline in components, should be migrated to tokens):

| Value | Usage |
|---|---|
| `#1E1B4B` | Active button press state (darkest indigo) |
| `#0F172A` | Register impact panel background gradient start |
| `#1E1B4B` | Register impact panel background gradient mid |
| `#0F766E` | Register impact panel background gradient end (teal) |

---

### 15.3 Typography — implemented

| Property | Value |
|---|---|
| Primary font | Geist Sans (via `next/font/google`) |
| Monospace font | Geist Mono (via `next/font/google`) |
| CSS variable | `--font-geist-sans`, `--font-geist-mono` |
| Body smoothing | `-webkit-font-smoothing: antialiased`, `-moz-osx-font-smoothing: grayscale` |
| Base font family | `var(--font-geist-sans)` on `body` |

Fallback stack:
```css
"Geist", Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif
```

---

### 15.4 Icon library — implemented

**Icon library: lucide-react** (already a project dependency; `^1.81.0`).

Icons are proxied through a thin barrel file at `src/components/icons/index.tsx` that re-exports each icon as a typed `forwardRef` SVG component. This keeps imports short (`@/components/icons`) and allows icon swaps without touching every consumer.

**Rule: use `lucide-react` for all icons.** The `@hugeicons/react` package is not installed and must not be added. The `.agents/skills/better-icons` skill has been deleted.

**Standard icon size:** 16 px for inline controls, 18–20 px for feature icons in cards, 20–24 px for empty states.

**Stroke weight:** 2 px (lucide default) throughout.

Icons currently exported from `src/components/icons/index.tsx`:

`AlertCircle`, `AlertTriangle`, `ArrowLeft`, `ArrowRight`, `BookOpen`, `Building2`, `Calendar`, `Check`, `CheckCircle2`, `ChevronDown`, `ChevronLeft`, `ChevronRight`, `Clock`, `Copy`, `Eye`, `EyeOff`, `File`, `FileCheck2`, `FileEdit`, `FileQuestion`, `FileSearch`, `FileText`, `FolderOpen`, `HelpCircle`, `Info`, `LayoutDashboard`, `Lock`, `LogOut`, `MapPin`, `Menu`, `Pencil`, `Plus`, `Quote`, `RefreshCw`, `Scale`, `Search`, `ShieldCheck`, `Sparkles`, `Tag`, `Target`, `Trash2`, `Upload`, `User`, `X`

---

### 15.5 App layout and navigation — implemented

#### Desktop sidebar

- **Width:** 240 px (`w-60`), fixed left, full height
- **Background:** `#FFFFFF`, `border-r border-slate-200`
- **Logo area:** 32×32 px app icon + "ResolveAI" wordmark, padded `px-5 py-5`
- **"New complaint" CTA:** full-width indigo button at top of nav, `bg-[#3730A3]`, 16 px `Plus` icon
- **Nav items:** `LayoutDashboard` → Home (`/dashboard`), `FolderOpen` → My cases (`/cases`)
- **Active nav:** `bg-[#EEF2FF] text-[#3730A3]`; inactive: `text-slate-600 hover:bg-slate-50`
- **User profile:** initials avatar (`bg-[#EEF2FF] text-[#3730A3]`), name, email at bottom
- **Sign out:** ghost button with `LogOut` icon, bottom of sidebar

#### Mobile

- **Top bar:** logo + hamburger `Menu` icon, `lg:hidden`
- **Mobile drawer:** full-height `fixed inset-0 z-50` overlay with scrim, `w-72 max-w-full`
- **Close:** `X` icon button, `Escape` key supported on public nav

#### Case-level navigation

Defined in `caseNavItems` (used by `CaseTabs`):
- Documents (`FileText`)
- Timeline (`Clock`)
- AI Analysis (`Sparkles`)
- Drafts (`FileText`)

#### Breadcrumbs

Rendered by `Breadcrumb` component in `nav.tsx`, `ChevronRight` separator, `text-sm text-slate-500`.

---

### 15.6 Public landing page — implemented

**Route:** `/`

**Nav links:** How it works (`/#how-it-works`), Features (`/#features`), About (`/#trust`), FAQ (`/#faq`) + Login + Get started CTA

**Section order:**
1. `PublicNav` — sticky, `bg-white border-b border-slate-200`
2. Hero — white bg, 12-col grid, left text + right product preview card
3. The problem — `#F8FAFC` bg, 2-col layout
4. How it works (`#how-it-works`) — white bg, 5-col step cards
5. Capabilities (`#features`) — `#F8FAFC` bg, 2×3 grid
6. Trust (`#trust`) — white bg, 4-col grid
7. Benefit statement — `#F8FAFC` bg, centred quote
8. FAQ (`#faq`) — white bg, `<details>` accordion with `ChevronDown` rotation
9. Final CTA — **`#3730A3` background**, white text
10. `PublicFooter` — `bg-slate-50`, 3-col grid, legal disclaimer

**Hero CTA ("Start a complaint"):** Replaced with `SpecularButton` component (WebGL specular-light effect):
- `tint="#3730A3"`, `tintOpacity=0.96`, `textColor="#ffffff"`
- `lineColor="#c7d2fe"` (indigo-200), `baseColor="#312E81"`
- `size="md"`, `radius=10`, `followMouse`, `proximity=220`

**Final CTA section ("Start a complaint" on indigo background):**
- `SpecularButton` with `tint="#ffffff"`, `tintOpacity=0.96`, `textColor="#3730A3"`, `lineColor="#ffffff"`, `baseColor="#a5b4fc"`

**Secondary CTA ("See how it works"):** Plain `<Link>` with `border border-slate-200 bg-white` styling.

**Max content width:** `max-w-6xl` (`1152 px`) for all sections.

---

### 15.7 Authentication pages — implemented

#### Register (`/register`)

- **Layout:** 2-col on `lg`, left = form, right = `RegisterImpactPanel`
- **Logo:** `/icon-192.png`, 32×32 px, rounded-lg
- **Fields:** Display name, Email, Password (show/hide `Eye`/`EyeOff`), Confirm password, Terms checkbox
- **Validation:** Zod (`registerSchema`) + React Hook Form, `onBlur` mode
- **Submit button:** `Button` default variant (indigo), full-width, `isLoading` spinner
- **Legal note:** "not legal advice" plain-text disclaimer inline

#### `RegisterImpactPanel`

- Dark gradient panel: `from-[#0F172A] via-[#1E1B4B] to-[#0F766E]`
- Auto-advances slides every 6500 ms (pauses on hover/focus)
- Respects `prefers-reduced-motion`
- 3 slides: Case clarity · Consumer rights · Resolution-ready
- Icon set: `FileSearch`, `Clock`, `Scale`, `ShieldCheck`, `Sparkles`, `CheckCircle2`
- Carousel dots: teal active (`w-6 bg-teal-300`), inactive (`w-2 bg-white/35`)
- Controls: `ChevronLeft`/`ChevronRight` ghost circle buttons

---

### 15.8 Application shell — implemented

**Route group:** `(app)` with shared `layout.tsx`.

Layout: flex row on `lg` (sidebar + main), flex column on mobile (top bar + main).

Main content area: `flex-1 overflow-auto`, no max-width constraint at the shell level (each page controls its own `max-w`).

---

### 15.9 New case page — implemented

**Route:** `/cases/new`

Replaced the flat single-page form with a **4-step `Stepper` component**:

| Step | Title | Fields |
|---|---|---|
| 1 | Overview | Title *, Category *, Product/service *, Model/identifier |
| 2 | Parties | Seller name, Manufacturer name |
| 3 | Date & Location | Purchase date, State (select), City |
| 4 | Issue & Outcome | Issue description *, Requested outcome *, Info alert |

**Stepper props used:** `theme="light"`, `accentColor="#3730A3"`, `radius=16`, `width="100%"`, `linear=false`.

Steps 1 and 4 gate progression with `trigger()` validation before advancing. Cancel button in page header (not inside stepper).

---

### 15.10 Analysis page — implemented

**Route:** `/cases/[caseId]/analysis`

**Running state:** Replaced `LoadingSpinner` with `LatticeLoader`:
- `pattern="orbit"`, `grid=3`, `shape="round"`
- `color="#3730A3"`, `glow=true`, `glowColor="rgba(55,48,163,0.35)"`
- `cellSize=8`, `gap=3`, `fontSize=15`, `showTimer=true`

**Completed state:** Frozen `LatticeLoader` with `status="done"`:
- `doneColor="#15803D"`, `cellSize=5`, `showTimer=false`

---

### 15.11 UI component catalogue — implemented

| Component | File | Key design properties |
|---|---|---|
| `Button` | `ui/button.tsx` | CVA; variants: default (indigo), secondary, outline, ghost, destructive, link; sizes: sm/md/lg/icon; `isLoading` spins a `LoadingSpinner` |
| `Input` | `ui/input.tsx` | Label above, hint below, error below hint; focus ring `ring-[#3730A3]`; h-10, rounded-lg |
| `Textarea` | `ui/textarea.tsx` | Same style conventions as Input |
| `Select` | `ui/select.tsx` | Same style conventions as Input |
| `Badge` | `ui/badge.tsx` | Variants: default, blue (indigo), green, amber, red, purple, slate; pill shape |
| `Card` | `ui/card.tsx` | `rounded-lg border border-slate-200 bg-white shadow-sm`; CardHeader, CardTitle, CardDescription, CardContent, CardFooter sub-components |
| `Alert` | `ui/alert.tsx` | Variants: info (blue), success (green), warning (amber), error (red); icon left, text right |
| `LoadingSpinner` | `ui/loading-spinner.tsx` | Sizes: sm/md/lg; `border-t-blue-600` spinner, `role="status"` |
| `Toast` / `useToast` | `ui/toast.tsx` | Context-based; variants: info, success, warning, error |
| `SpecularButton` | `ui/specular-button.tsx` | WebGL specular-light CTA button; supports `href` for Link usage; tuned to indigo brand palette |
| `Stepper` / `Step` | `ui/stepper.tsx` | Animated multi-step form wizard; `theme="light"`, `accentColor` for brand; uses `lucide-react` icons |
| `LatticeLoader` | `ui/lattice-loader.tsx` | Animated lattice progress indicator; replaces spinner on analysis page |

---

### 15.12 Shared layout components

| Component | File | Purpose |
|---|---|---|
| `AppNav` | `layout/nav.tsx` | Authenticated sidebar + mobile drawer |
| `Breadcrumb` | `layout/nav.tsx` | Page context trail |
| `CaseTabs` | `layout/case-tabs.tsx` | Case-level tab strip |
| `PublicNav` | `layout/public-nav.tsx` | Sticky public header + mobile fullscreen drawer |
| `PublicFooter` | `layout/public-nav.tsx` | Footer with 3-col layout and legal notice |

---

### 15.13 Scrollbar styling — implemented

```css
scrollbar-width: thin;
scrollbar-color: var(--border) transparent;
/* WebKit */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
```

---

### 15.14 Global animation — implemented

```css
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(4px); }
  to   { opacity: 1; transform: translateY(0); }
}
```

Used by `RegisterImpactPanel` slide transitions and other entrance animations.

`prefers-reduced-motion` global override: sets all `animation-duration` and `transition-duration` to `0.01ms`.

---

### 15.15 App metadata — implemented

| Property | Value |
|---|---|
| Default title | "ResolveAI — Consumer Rights Assistant" |
| Title template | `%s \| ResolveAI` |
| Description | "Evidence-first AI assistant to help Indian consumers…" |
| Keywords | consumer rights, complaint, India, consumer protection |
| Favicon sizes | 16, 32, 192, 512 px + Apple Touch (180 px) |
| `lang` | `en` |

---

### 15.16 Project conventions — implemented

- **Icons:** always from `lucide-react` via `@/components/icons` barrel. Never use `@hugeicons/react` or any other icon library.
- **Styling:** Tailwind utility classes; CSS custom properties for brand tokens. No CSS modules. No styled-components.
- **Routing:** Next.js App Router. Authenticated pages in `(app)` route group.
- **API calls:** centralised in `lib/api.ts`. Mock flag `USE_MOCKS` for development.
- **Form validation:** Zod schemas in `lib/schemas.ts`; React Hook Form for all forms.
- **TypeScript:** strict mode; `any` is forbidden; CSS variable injection via `as CSSProperties` or `as unknown as CSSProperties`.
- **Motion:** `SpecularButton` and `Stepper` use `requestAnimationFrame`-based animation. `LatticeLoader` uses CSS keyframes. All respect `prefers-reduced-motion`.

---

## 4. Visual identity and design system

### Overall direction

A calm, modern, trustworthy legal-tech product. It should feel as considered as a high-quality productivity tool, while remaining approachable to people who are not technically or legally experienced.

Use:
- warm-neutral or cool-neutral light surfaces;
- deep ink/navy for text;
- restrained indigo as the main interactive colour;
- subtle borders instead of heavy shadows;
- generous but disciplined whitespace;
- clear typography and strong content hierarchy;
- simple line icons;
- small, purposeful motion.

Avoid:
- neon gradients and glowing AI effects;
- excessive purple gradients;
- glassmorphism;
- oversized rounded cards everywhere;
- excessive pill-shaped buttons;
- decorative charts with no decision value;
- stock legal imagery, gavels, scales, courthouse columns, or generic AI robot illustrations;
- multiple competing accent colours;
- large empty hero areas that push the actual task below the fold.

### 4.1 Typography — use one family consistently

**Primary font: Geist Sans.**

Use Geist Sans for the interface, headings, body text, labels, navigation, buttons, tables, and forms. It is clean, contemporary, readable, and suitable for a product interface.

**Monospace: Geist Mono.**

Use Geist Mono only for case IDs, reference codes, technical identifiers, and other genuinely monospaced values. Do not use it for normal paragraphs.

If Geist cannot be loaded reliably in the existing project, use this fallback stack:

```css
font-family: "Geist", Inter, ui-sans-serif, system-ui, -apple-system,
  BlinkMacSystemFont, "Segoe UI", sans-serif;
```

Do not mix several font families for visual variety. Ensure the chosen font has a reliable fallback and that Hindi/Indic text uses an appropriate system fallback where needed.

### 4.2 Type scale

Use a consistent scale. These are starting values, not a reason to force every screen to use every level.

| Role | Desktop | Mobile | Weight | Usage |
|---|---:|---:|---:|---|
| Display | 40–48 px | 32–36 px | 600 | Landing-page hero only |
| H1 | 30–32 px | 26–28 px | 600 | Main page title |
| H2 | 22–24 px | 20–22 px | 600 | Major section heading |
| H3 | 18–20 px | 18 px | 600 | Card/section title |
| H4 | 16 px | 16 px | 600 | Small subsection |
| Body | 14–16 px | 14–16 px | 400 | Main content |
| Supporting | 13–14 px | 13–14 px | 400 | Helper text and metadata |
| Label | 12–13 px | 12–13 px | 500 | Field labels and compact metadata |
| Micro | 11–12 px | 11–12 px | 500 | Rare; never use for essential instructions |

Recommended body line-height: **1.5–1.65**. Headings should have compact but comfortable line-height. Do not use tiny grey text for important information.

### 4.3 Colour tokens

Use semantic tokens rather than hardcoding colours in components.

Suggested starting palette:

| Token | Value | Use |
|---|---|---|
| `--background` | `#F8FAFC` | App canvas |
| `--surface` | `#FFFFFF` | Cards, panels, menus |
| `--surface-muted` | `#F1F5F9` | Subtle secondary surfaces |
| `--foreground` | `#111827` | Main text |
| `--muted-foreground` | `#64748B` | Supporting text |
| `--border` | `#E2E8F0` | Dividers and outlines |
| `--primary` | `#3730A3` | Primary actions and active states |
| `--primary-hover` | `#312E81` | Hover state |
| `--primary-soft` | `#EEF2FF` | Subtle selected/active backgrounds |
| `--success` | `#15803D` | Completed/success |
| `--warning` | `#B45309` | Attention required |
| `--danger` | `#B91C1C` | Destructive/error |
| `--info` | `#0369A1` | Informational state |

Requirements:
- Verify text/background contrast; do not rely on colour alone to communicate status.
- Use semantic status colours consistently.
- Reserve saturated colours for meaningful actions and states.
- Dark mode is optional and should only be implemented if it can be maintained consistently. Do not delay core UX to build it.

### 4.4 Spacing, shape, and elevation

Use a 4 px base spacing system.

| Token | Value | Typical use |
|---|---:|---|
| `space-1` | 4 px | Icon/text micro-gap |
| `space-2` | 8 px | Compact control spacing |
| `space-3` | 12 px | Related elements |
| `space-4` | 16 px | Default component spacing |
| `space-5` | 20 px | Form groups |
| `space-6` | 24 px | Card padding / sections |
| `space-8` | 32 px | Major section spacing |
| `space-10` | 40 px | Large page gaps |
| `space-12` | 48 px | Major layout separation |

- Standard control height: 40–44 px.
- Primary touch target: aim for at least 44 × 44 px.
- Inputs and buttons: 8–10 px radius.
- Cards and panels: 10–14 px radius.
- Large dialogs: 14–16 px radius.
- Use 1 px borders for most separation.
- Use shadows sparingly, mainly for menus, popovers, and elevated dialogs.
- Avoid nesting cards inside cards without a clear reason.

### 4.5 Icons

Use one consistent line-icon family, preferably **Lucide** if it is already available or fits the current stack.

- Use icons to reinforce familiar labels, not replace them.
- Keep common icons around 16–20 px.
- Use consistent stroke weight.
- Do not mix emoji, filled icons, and unrelated icon styles in navigation.
- Icon-only buttons must have accessible names and visible tooltips where appropriate.

---

## 5. Components and interaction standards

### Buttons

Use three clear levels:

1. **Primary:** one main action, such as Continue, Save, or Create complaint.
2. **Secondary:** useful alternatives, such as Back or Preview.
3. **Tertiary/ghost:** low-emphasis actions, such as View details.

Use destructive styling only for destructive actions. Do not make every button primary. Use action labels that describe the outcome: “Upload documents”, “Review analysis”, “Save draft”, not vague labels such as “Submit” when a clearer label is possible.

Button states:
- default;
- hover;
- focus-visible;
- pressed;
- disabled;
- loading.

Prevent duplicate submissions while an operation is in progress. Keep button dimensions stable when loading.

### Forms

- Put visible labels above inputs.
- Do not use placeholder text as the only label.
- Explain why a field is needed when the reason is not obvious.
- Mark optional fields explicitly where useful; do not mark every field with confusing symbols.
- Validate at the appropriate time, not aggressively on every keystroke.
- Place errors next to the field and explain how to fix them.
- Preserve entered data when validation fails.
- Group related fields and avoid long, intimidating forms.
- Use sensible defaults only when they are safe and accurate.
- Ask for sensitive personal information only when required for a clear product purpose.

### Menus and dialogs

- A menu button should open a compact, labelled menu with predictable keyboard behaviour.
- Use menus for secondary actions, not to hide the primary workflow.
- Dialogs should be reserved for focused decisions, confirmations, and short tasks.
- Use a full page or mobile sheet for complex workflows instead of squeezing them into a modal.
- Destructive confirmation must state exactly what will be deleted or changed.
- Support Escape to close where appropriate, return focus to the trigger, and prevent accidental background interaction.

### Cards and panels

Use cards only when they group related information or provide a useful action. Prefer a simple heading and content over a card for every paragraph.

### Tables and lists

- Use tables for genuinely comparable structured information.
- On mobile, convert tables into readable stacked rows or an intentional horizontal scroll region.
- Provide search, filters, sorting, and pagination only when the amount of data justifies them.
- Make row actions discoverable without requiring hover.

### Feedback

Use:
- inline validation for form problems;
- toast notifications for brief completed actions;
- persistent banners for important case-level notices;
- empty states with a clear next action;
- error panels with retry or recovery guidance;
- confirmation dialogs for irreversible actions.

Do not use a toast as the only indication of an important failure.

---

## 6. Core screens and required UX

Implement only the screens supported by the current backend and product scope. Where an integration does not exist, show an honest unavailable/coming-soon state or omit the action. Do not create fake functionality.

### 6.1 Public landing page

Purpose: explain the product and help a visitor decide whether to start.

Recommended order:
1. Simple navbar: logo, How it works, About/FAQ, Log in, Get started.
2. Hero: clear value proposition, short supporting explanation, one primary CTA.
3. A real product preview or carefully designed interface preview.
4. How it works: Describe → Add documents → Understand → Take action.
5. Key capabilities, explained in user language.
6. Trust section: evidence, citations, privacy, limitations.
7. FAQ.
8. Footer: contact, privacy, terms, relevant disclaimers.

Suggested headline:

**Understand your consumer rights. Know what to do next.**

Supporting copy:

“Bring together the details and documents related to your issue. ResolveAI helps you understand relevant information, review possible next steps, and prepare clearer communications.”

Primary CTA: **Start a complaint** or **Get started**, depending on authentication flow.

Do not promise that ResolveAI will win a case, force a refund, or resolve a dispute automatically.

### 6.2 Authentication and onboarding

- Keep login and registration visually simple.
- Ask only for information needed to create an account.
- Explain why email verification or other checks are required.
- Provide clear password visibility, validation, and recovery.
- Do not force a long onboarding tour.
- After sign-in, take users to Home or their most recent active case.
- If the user is new, show one clear first action.

### 6.3 Home dashboard

The dashboard is a starting point, not an analytics product.

Recommended hierarchy:
1. Friendly page title and short context.
2. One prominent **Start a new complaint** action.
3. Resume card for the most recently active case, if one exists.
4. A short list of recent cases.
5. A helpful empty state for new users.
6. Optional recent activity only if it helps the user understand meaningful changes.

Avoid:
- arbitrary charts;
- vanity metrics;
- multiple statistic cards with little value;
- large “AI insights” panels that repeat other content;
- duplicated quick-action buttons.

### 6.4 Complaint intake wizard

This is a core experience. Break the intake into short, understandable steps and show progress.

Suggested steps:
1. **Describe the issue** — free-text description in ordinary language.
2. **Purchase or service details** — product/service, seller, date, amount, and order/reference number where available.
3. **What went wrong?** — simple categories such as defective product, refund issue, warranty issue, service problem, misleading information, or other.
4. **What have you tried?** — contact with seller/support, responses received, and dates where known.
5. **What outcome do you want?** — repair, replacement, refund, explanation, compensation, or other.
6. **Add documents** — relevant evidence.
7. **Review** — a clear summary before saving/creating the case.

Rules:
- Keep each step short.
- Explain that users can say “I’m not sure” or skip non-essential details where appropriate.
- Save drafts automatically when technically supported; show the saved state.
- Preserve data when moving backwards.
- Clearly distinguish required from optional fields.
- Avoid asking users to identify laws or choose technical legal claims.
- Do not block progress for information that can be collected later.
- Allow users to review and correct extracted information.
- Do not imply that creating a ResolveAI case files a complaint with a government authority.

### 6.5 Case list and case detail

Case list:
- clear case title;
- seller/product context where available;
- last updated date;
- understandable status;
- one obvious way to reopen the case;
- useful search/filter only when there are enough cases to need them.

Case detail:
- case title and current state;
- concise issue summary;
- next recommended action;
- relevant case sections: Overview, Documents, Analysis, Drafts/Action plan, Activity;
- clear timestamps and source links;
- edit/correct case details;
- archive/delete only where supported and with confirmation.

Separate these concepts:
- ResolveAI's internal processing state;
- whether the user has reviewed the analysis;
- whether the user has contacted the seller;
- whether a formal external complaint has actually been filed;
- the outcome of any external process.

Never combine them into one misleading “case status”.

### 6.6 Document upload and management

Support only file types and sizes actually accepted by the backend.

The UI should provide:
- drag-and-drop on desktop;
- file picker and camera/photo selection where supported on mobile;
- accepted file types and size limits before upload;
- upload progress;
- retry after recoverable failure;
- clear duplicate/unsupported-file errors;
- document name, type, date, and processing state;
- preview or download where supported;
- remove/replace with confirmation;
- a way to identify which case a document belongs to.

Suggested document states:
- Waiting to upload
- Uploading
- Uploaded
- Processing
- Ready for review
- Processing failed

Do not label a document “analysed” merely because the upload succeeded. Make OCR/extraction failure visible and provide a recovery path.

### 6.7 AI analysis workspace

This is the product's signature experience, but it must remain readable and not become a dense legal research console.

Recommended structure:

1. **Summary** — a short plain-language explanation of the issue.
2. **What we found** — findings grouped by topic.
3. **Evidence** — user documents and extracted facts supporting each finding.
4. **Relevant information** — applicable legal/policy sources with citations and dates.
5. **What is uncertain** — missing facts, conflicting documents, or limitations.
6. **Next steps** — prioritised actions written in plain language.

For every substantive legal or policy finding, provide:
- the claim or explanation;
- the source and specific provision/section where available;
- a direct citation or source link;
- supporting user evidence, if any;
- applicability/uncertainty explanation;
- a way to inspect the source.

Distinguish:
- user-provided facts;
- machine-extracted facts that need review;
- external legal/policy sources;
- AI interpretation or inference;
- unknown or missing information.

Do not use an unexplained numerical “confidence score” as a substitute for reasoning. Prefer plain labels such as “Supported by the uploaded document”, “Needs confirmation”, or “Insufficient information”, with a short explanation.

If no reliable source is retrieved, say so. Never fabricate a statute, section number, case citation, policy clause, or quotation.

### 6.8 Contextual AI assistant

The assistant should be available in the context of a case, not presented as a disconnected generic chatbot.

- Make the active case context visible.
- Explain what documents or information the answer used.
- Cite relevant sources and let users open them.
- Offer useful example prompts only when the user has not started typing.
- Let users ask follow-up questions.
- Provide copy/share actions where appropriate.
- Keep conversation history tied to the correct case.
- Clearly distinguish generated suggestions from verified facts.

Do not let chat become the only way to access core product functions. Important findings and next steps must also exist in structured, reviewable UI.

### 6.9 Draft and communication generator

Allow users to prepare practical communications such as:
- a message to the seller;
- a customer-support escalation;
- a warranty/refund request;
- a structured complaint draft;
- a chronology or evidence summary.

Provide:
- document type;
- editable generated content;
- source/evidence references where relevant;
- review before export;
- copy and download only where implemented;
- clear indication that the user should verify details before sending.

Never invent names, order IDs, dates, amounts, interactions, evidence, or legal references. Use placeholders or ask the user when information is missing.

### 6.10 Help, privacy, and account settings

Keep help close to where users need it. Provide concise explanations and a clear support route if available.

Settings should include only supported options, such as:
- profile details;
- password/security;
- notification preferences;
- privacy and data controls;
- document/account deletion;
- sign out.

Explain what happens to uploaded documents and personal information in plain language. Link to the actual privacy policy. Do not make unsupported security or confidentiality claims.

---

## 7. Essential states often forgotten

Every major screen and component must be designed for more than the ideal success path.

| State | Required behaviour |
|---|---|
| First-time user | Explain the next useful action |
| Empty list | Helpful message and relevant CTA |
| Loading | Skeleton or meaningful progress |
| Slow operation | Explain that work is still in progress; avoid false completion |
| Network failure | Preserve user input and offer retry |
| Upload failure | Identify the file and explain recovery |
| Unsupported file | State accepted formats/limits |
| Extraction failure | Keep the file visible and allow retry/replacement |
| Partial analysis | Show what completed and what did not |
| No relevant source found | Be transparent; do not invent a source |
| Missing information | Ask for only the specific information needed |
| Permission denied | Explain why access is unavailable |
| Session expired | Preserve recoverable work and provide sign-in path |
| Empty search result | Explain how to change or clear filters |
| Destructive action | Confirm exact consequence |
| Unsaved changes | Warn before losing edits |
| Small viewport | Reflow without hiding essential actions |
| Long content | Maintain readable line length and navigation |

Also consider:
- slow or interrupted uploads;
- repeated clicks and duplicate submissions;
- expired download links;
- deleted or replaced documents referenced by an analysis;
- stale analysis after a user edits case details;
- conflicting information between documents;
- a user returning to a partially completed wizard;
- backend processing that finishes after the user leaves the page.

---

## 8. Trust, legal clarity, and privacy

This is a consumer-rights product. Trust is a functional requirement.

- Use plain-language disclaimers at relevant moments, not a wall of legal text on every screen.
- Explain that AI-generated information can be incomplete or incorrect.
- Do not present ResolveAI as a lawyer, court, government portal, or official complaint-filing authority unless a real authorised integration exists.
- Do not imply that a complaint has been filed externally unless the backend confirms it.
- Make source dates and jurisdiction visible where relevant.
- Make it clear when a source may not apply to the user's exact facts.
- Do not expose sensitive document contents in notifications or URLs.
- Avoid putting personal information into analytics events or logs.
- Make upload, retention, deletion, and access behaviour consistent with the actual backend and privacy policy.
- Use explicit confirmation for actions with irreversible consequences.

For India-facing content, be careful about jurisdiction and the difference between general consumer information, platform guidance, and formal legal advice. Use authoritative sources and current legal text in the backend/retrieval layer; the frontend must not manufacture legal authority.

---

## 9. Accessibility and responsive requirements

Target WCAG 2.2 AA practices where feasible.

- Semantic HTML and correct heading order.
- Full keyboard navigation.
- Visible focus indicators.
- Proper labels and accessible error messages.
- Screen-reader announcements for asynchronous status changes.
- Sufficient contrast.
- No colour-only status communication.
- Respect reduced-motion preferences.
- Useful alt text for meaningful images.
- Dialog focus management.
- Touch targets around 44 × 44 px.
- Avoid hover-only functionality.
- Support browser zoom and text resizing.

Responsive priorities:
- Mobile: complete intake, upload, read findings, view case status, and access next steps.
- Tablet: comfortable reading and document review.
- Desktop: efficient multi-panel document and analysis workspace.

Do not force a three-column analysis layout onto mobile. Reorder it into a readable single-column flow, with evidence/source details accessible through expandable sections or dedicated views.

---

## 10. Motion and micro-interactions

Use motion only to communicate state or improve continuity.

Good uses:
- subtle hover/focus transitions;
- menu and dialog entrance;
- progress changes;
- upload progress;
- expanding evidence/source details;
- saved-state feedback.

Avoid:
- constant floating elements;
- animated gradients;
- excessive parallax;
- distracting page transitions;
- animations that delay a user's action.

Respect `prefers-reduced-motion`.

---

## 11. Frontend architecture and implementation rules

Adapt to the actual repository. Do not reorganise the project just to match an example structure.

Recommended separation of concerns:

- **App shell:** navigation, header, page layout, responsive behaviour.
- **Design system:** tokens, typography, colours, spacing, primitives.
- **Feature components:** cases, intake, documents, analysis, assistant, drafts.
- **Services:** API calls and backend integration.
- **Types/schemas:** shared data contracts and form validation.
- **Utilities:** formatting, status mapping, file validation.

Rules:
1. Inspect the current framework, routing, styling system, components, API contracts, and existing work before editing.
2. Reuse existing dependencies and patterns where sound.
3. Do not replace working functionality with static mock screens.
4. Keep components cohesive and reusable, but do not abstract every small element.
5. Keep API/data logic out of presentational components.
6. Handle loading, error, empty, and success states explicitly.
7. Use real backend data when available.
8. Label mock data clearly and isolate it from production flows.
9. Do not invent API endpoints, response fields, or backend capabilities.
10. Maintain TypeScript correctness and existing lint/format/test standards.
11. Avoid unnecessary dependencies and large UI libraries if the current stack already provides the needed capability.
12. Do not make unrelated backend, authentication, or infrastructure changes during a frontend design task without identifying the need first.

### Suggested feature boundaries

Use these as conceptual boundaries, not a mandatory directory tree:

- authentication
- dashboard/home
- complaint intake
- case management
- document management
- analysis and citations
- contextual assistant
- draft generation
- help and settings

---

## 12. Definition of done

A frontend screen is not complete merely because it looks attractive.

For each implemented screen, verify:

### Visual quality
- Consistent typography, spacing, colour, borders, and icon style.
- Clear hierarchy and one obvious primary action.
- No unnecessary cards, labels, metrics, or decoration.
- Content remains readable at realistic data lengths.

### UX quality
- A first-time user can understand what to do.
- The current state and next action are clear.
- Forms preserve data and explain errors.
- No dead buttons or misleading controls.
- Empty, loading, failure, and success states exist.
- Destructive actions are safe and understandable.

### Technical quality
- Responsive at mobile, tablet, and desktop widths.
- Keyboard navigation works.
- No horizontal overflow or clipped content.
- No console errors or broken routes.
- API contracts remain intact.
- Typecheck, lint, tests, and build pass according to the repository's existing scripts.

### Product integrity
- No fake AI results or legal citations.
- No false claims that a complaint was filed or resolved.
- User-provided facts are distinguishable from AI interpretation.
- Documents and analysis states are truthful.
- Privacy statements match actual behaviour.

---

## 13. Prioritisation

Do not build every possible feature at once. Prioritise a coherent end-to-end user journey.

### P0 — Foundation
- Design tokens and typography.
- Responsive app shell and navigation.
- Public landing page.
- Authentication states.
- Shared form, button, feedback, and layout components.

### P1 — Core user journey
- Home dashboard.
- Complaint intake wizard.
- Case list and case detail.
- Document upload and management.
- Analysis results with evidence/source references.
- Loading, failure, empty, and recovery states.

### P2 — Practical assistance
- Contextual AI assistant.
- Draft generation and editing.
- Activity history.
- Help and account settings.

### P3 — Enhancements
- Multilingual interface.
- Advanced filtering and search.
- Optional dark theme.
- Additional accessibility and usability refinements.
- Further workflow improvements informed by user testing.

Do not let P2/P3 work delay a reliable P1 journey.

---

## 14. Product design test

Before adding any UI element, ask:

1. Which user problem does this solve?
2. Does the user need it at this moment?
3. Is there a simpler way to achieve the same outcome?
4. Does it duplicate information or actions already visible?
5. What happens when the data is missing, delayed, or wrong?
6. Does it make the next step clearer?

If an element does not materially improve understanding, confidence, safety, or task completion, leave it out.

**The goal is not to make ResolveAI look complicated or futuristic. The goal is to make a complicated consumer problem feel simple, transparent, and manageable.**
