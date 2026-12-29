# Kradle — Product & Technical Design

**Date:** 2026-12-28
**Status:** Approved direction (Supabase, solo build, production-grade for real readers)
**Owner:** Solo developer
**Repo:** `apps/web` (Next.js 14 App Router) + `apps/engine` (FastAPI)

---

## 1. Intent and why

Kradle turns cluttered web articles, PDFs, and `.docx` files into a calm, ergonomic reading canvas with honest time-boxed sessions, full English/Urdu typography, and four eye-care themes.

It exists because reading long-form work on the web is hostile: ads, cookie walls, infinite scroll, and pure-black-on-white text. Kradle's promise is simple — **import anything readable, get clean typography, read in 10–15 minute sessions, never lose your place.**

**Success bar (chosen):** a genuinely usable, deployed tool for real readers, hardened against real-world edge cases. It should also be portfolio-ready, because that quality is the proof.

**Solo developer.** Every decision below favors low operational overhead, a small dependency surface, and work that one person can finish and maintain.

---

## 2. Goals, non-goals, anti-goals

### Goals (v1)

1. Import **URL**, **PDF**, **DOCX**, and **pasted text**; strip everything except readable content.
2. Display content with distinct **UI typography** and **reading typography**, including **native Nastaliq Urdu with RTL**.
3. Slice long documents into **~10–15 minute sessions** with explicit completion checkpoints and **resume-anywhere** progress on any device.
4. **Four reading themes** — Paper, Sepia, Charcoal, OLED — that pass WCAG AA for body text.
5. Per-user **library** with progress, and **settings synced** across devices.
6. **Deployed, secured, tested, monitored enough** that a stranger can use it without breaking it.

### Non-goals (v1)

Highlights/notes, text-to-speech, EPUB, offline sync, full-text search, sharing, social features, mobile apps, AI summaries, streak gamification, admin dashboard beyond Supabase Studio.

### Anti-goals

No recommendation feed, no notifications begging for attention, no decorative motion on the reading canvas, no storing user documents in an unsecured bucket, no rendering unsanitized HTML, no service-role key or engine key in the browser.

---

## 3. Decisions locked

| Area | Decision | Why |
|---|---|---|
| Backend services | **Supabase** (Auth, Postgres, Storage) | Relational data fits progress/checkpoints/stats; RLS is auditable SQL; `@supabase/ssr` is mature for Next 14; local dev works in Codespaces. |
| Engine | **FastAPI (Python 3.12)** stays, stateless, no DB credentials | Heavy document parsing belongs in its own service; clean boundary. |
| Hosting | **Vercel** (web) + **Fly.io or Render** (engine, Docker) + **Supabase Cloud** | Zero-ops for a solo dev. Keepalive ping prevents free-tier project pause. |
| Mock storage | **Not used** | Local Supabase (`supabase start`) replaces it; one storage path means no drift. |
| State/UI | Next 14 App Router + Tailwind 3.4; server components for data, client components only for interactive reader/theme | Keep client bundle small. |
| Validation | Pydantic v2 (engine), **Zod** (web route handlers & forms) | Shared shape checks at both boundaries. |
| Engine auth | `Authorization: Bearer <ENGINE_API_KEY>` on every route; server-to-server only | Engine is never called from the browser. |
| Testing | pytest + respx (engine); Vitest + Testing Library (web); Playwright for one critical flow | Cheap, targeted, run in CI. |
| Package manager | npm (existing lockfile) | No migration cost. |
| Python toolchain | Python 3.12 + venv; `pyproject.toml`-free, pinned `requirements*.txt` to match repo | Keeps current setup; note the dev PC has no Python — use Codespaces or install 3.12. |

### Resulting architecture

```
Browser ──▶ Next.js (Vercel)
              │  ├─▶ Supabase Auth (session cookies via @supabase/ssr)
              │  ├─▶ Supabase Postgres + Storage (user-scoped client, RLS)
              │  └─▶ FastAPI Engine (server-to-server, Bearer ENGINE_API_KEY)
              │          └─▶ extracts + sanitizes + slices URL / PDF / DOCX / text
              └─▶ Supabase Storage signed upload URL (browser PUTs original file directly)
```

The browser never talks to the engine, never holds a service-role key, and never sees another user's rows. Files bypass Vercel's request-body limit by uploading directly to Supabase Storage via a short-lived signed URL; the engine then downloads the file via a short-lived signed URL.

---

## 4. Design system

### 4.1 Theme tokens

Every theme defines the same token set. Dark themes use `color-scheme: dark`.

| Token | Paper | Sepia | Charcoal | OLED |
|---|---|---|---|---|
| `canvas` (page bg) | `#FAFAFA` | `#FBF0D9` | `#18181B` | `#000000` |
| `surface` (cards/panels) | `#FFFFFF` | `#FFF8E8` | `#202024` | `#0A0A0B` |
| `ink` (body text) | `#1F2937` | `#5F4B32` | `#E4E4E7` | `#D1D5DB` |
| `muted` (subtext) | `#6B7280` | `#6F5E48`¹ | `#A1A1AA` | `#9CA3AF`¹ |
| `line` (dividers) | `#E5E7EB` | `#E6D7B8` | `#27272A` | `#27272A` |
| `inputBorder` | `#6B7280` | `#6F5E48` | `#71717A` | `#71717A` |
| `primary` (action bg) | `#475569` | `#475569` | `#64748B`² | `#64748B`² |
| `primaryFg` | `#FFFFFF` | `#FFFFFF` | `#FFFFFF` | `#FFFFFF` |
| `primaryHover` | `#334155` | `#334155` | `#596A80` | `#596A80` |
| `accent` (fills, rings, indicator — **not text**) | `#3B82F6` | `#3B82F6` | `#3B82F6` | `#3B82F6` |
| `accentText` (links, active labels) | `#1D4ED8` | `#1D4ED8` | `#60A5FA` | `#60A5FA` |

¹ Corrected from the original brief: `#8C7A61` on `#FBF0D9` is 3.66:1 and `#6B7280` on `#000000` is 4.34:1 — both fail WCAG AA (4.5:1) for body text. The replacements are `#6F5E48` (5.51:1) and `#9CA3AF` (8.27:1).
² `#475569` with white text meets text contrast (7.58:1) but sits only 2.36:1 against `#18181B`; `#64748B` keeps white text at 4.76:1 and raises button-vs-canvas to 3.72:1.

Verified ratios (enforced by tests — see §10):

| Pair | Paper | Sepia | Charcoal | OLED |
|---|---|---|---|---|
| `ink` on `canvas` | 14.06 | 7.31 | 13.96 | 14.25 |
| `muted` on `canvas` | 4.63 | 5.51 | 6.91 | 8.27 |
| `primaryFg` on `primary` | 7.58 | 7.58 | 4.76 | 4.76 |
| `accentText` on `canvas` | 6.42 | 5.93 | 6.97 | 8.26 |
| `accent` on `canvas` (non-text ≥3) | 3.52 | 3.25 | 4.82 | 5.71 |
| `inputBorder` on `canvas` (non-text ≥3) | 4.63 | 5.51 | 3.58 | 4.20 |

**Rules**

- `#3B82F6` is never used for text on light themes. Active tabs use `accentText` for the label plus an `accent` underline/pill (or a tinted background with `accentText`).
- Primary buttons are `primary`/`primaryFg`, hover `primaryHover`. Secondary buttons are transparent with `line` border and `ink` text.
- Focus rings: 2px `accent` offset 2px, visible on every theme.
- No pure black text on pure white anywhere; body text never uses `#000`/`#fff` except `primaryFg` on buttons.

### 4.2 Typography

| Role | Font (Google Fonts via `next/font`) | CSS var | Weights |
|---|---|---|---|
| UI / system | **Inter** | `--font-inter` | variable (use 400/500/600) |
| EN reading | **Literata** (default) | `--font-literata` | variable |
| EN reading | **Merriweather** | `--font-merriweather` | variable |
| EN reading | **Atkinson Hyperlegible** | `--font-atkinson` | 400, 700 |
| EN reading | **Nunito** | `--font-nunito` | variable |
| UR reading (primary) | **Noto Nastaliq Urdu** (default) | `--font-nastaliq` | variable |
| UR reading (backup) | **Lateef** | `--font-lateef` | 400 |

- Only **Inter** is preloaded. Reading fonts and Urdu fonts use `preload: false` so the first paint stays light; they load when text renders in them (`display: swap`). No reading font renders tofu while loading — system fallback stack sits behind each var.
- **Jameel Noori Nastaleeq is excluded from v1.** Its license is not OFL and is unclear for public redistribution. Do not commit the `.ttf` unless a license is verified in writing; revisit in backlog.
- The existing `public/fonts/NotoNastaliqUrdu.ttf` is superseded by `next/font` self-hosting and is removed in Milestone 0.

**Urdu / RTL rules (reader)**

- Nastaliq needs vertical room: line-height **2.1** for Urdu vs 1.7 for Latin; font-size +2px over the user's Latin size; letter-spacing 0; never `overflow: hidden` or fixed heights on text containers (descenders clip).
- Direction is decided per document from script analysis (`§6.4`), set as `dir="rtl"` on the reader content; `unicode-bidi: plaintext` on paragraphs keeps mixed English fragments ordered correctly.
- Reader chrome (progress, controls, next/previous) mirrors in RTL; icons that imply direction flip, logos do not.
- Font controls offer `Auto` (English font for Latin docs, Urdu font for Urdu docs) and explicit overrides.

### 4.3 Reader ergonomics

- Body measure: **60–72ch** (default 66ch), centered, generous margins; max content width ~720px for Latin, ~760px for Urdu.
- Default reading size 19px, adjustable 16–28px; line-height 1.5–2.2; width 52–80ch.
- Settings drawer groups: Theme (4 swatches), Reading font, Size, Line height, Width, Language-specific font. Changes apply instantly and persist.
- Reading canvas is flat — no gradients, textures, shadows, or animations on text. Transitions only for chrome (fade/slide ≤200ms) and respect `prefers-reduced-motion`.
- Logo: `KradleMark` SVG React component using `currentColor` so it inherits `ink`; the existing `/brand/kradle-logo.svg` remains for metadata/social where a file is required.

---

## 5. Data model (Supabase Postgres)

All tables live in `public`, with RLS **enabled and forced** on every table. Migrations are SQL files in `supabase/migrations/` created with `supabase migration new` and applied with `supabase db reset` / `supabase db push`.

```
documents
  id            uuid pk default gen_random_uuid()
  user_id       uuid not null references auth.users(id) on delete cascade
  title         text not null
  author        text
  site_name     text
  source_type   text not null check (source_type in ('url','pdf','docx','text'))
  source_url    text
  storage_path  text                      -- bucket path for uploaded originals, null otherwise
  language      text not null default 'en' -- 'en' | 'ur' | 'und'
  direction     text not null default 'ltr' check (direction in ('ltr','rtl'))
  word_count    int  not null default 0
  est_minutes   int  not null default 0
  slice_count   int  not null default 0
  status        text not null default 'pending' check (status in ('pending','processing','ready','failed'))
  error_message text
  created_at    timestamptz not null default now()
  updated_at    timestamptz not null default now()
  index (user_id, created_at desc)

slices
  id            uuid pk default gen_random_uuid()
  document_id   uuid not null references documents(id) on delete cascade
  user_id       uuid not null references auth.users(id) on delete cascade   -- denormalized for RLS
  idx           int  not null
  html          text not null             -- engine-sanitized HTML
  word_count    int  not null
  est_minutes   int  not null
  start_heading text
  unique (document_id, idx)

reading_progress
  user_id          uuid not null references auth.users(id) on delete cascade
  document_id      uuid not null references documents(id) on delete cascade
  current_slice    int  not null default 0
  completed_slices int  not null default 0
  updated_at       timestamptz not null default now()
  primary key (user_id, document_id)

slice_completions
  user_id      uuid not null references auth.users(id) on delete cascade
  document_id  uuid not null references documents(id) on delete cascade
  slice_idx    int  not null
  completed_at timestamptz not null default now()
  primary key (user_id, document_id, slice_idx)

user_settings
  user_id       uuid pk references auth.users(id) on delete cascade
  theme         text not null default 'paper' check (theme in ('paper','sepia','charcoal','oled'))
  reading_font  text not null default 'auto'
  urdu_font     text not null default 'noto-nastaliq'
  font_size     int  not null default 19 check (font_size between 16 and 28)
  line_height   numeric(3,2) not null default 1.7 check (line_height between 1.5 and 2.2)
  line_width    int  not null default 66 check (line_width between 52 and 80)
  show_images   boolean not null default true
  updated_at    timestamptz not null default now()
```

**Derived state:** document progress % = `completed_slices / slice_count`; "finished" when `current_slice >= slice_count`. No redundant progress columns on `documents`.

**RLS policies** (for every table, `using` + `with check`): `user_id = auth.uid()`. `slices` and `reading_progress`/`slice_completions` also validate that the referenced document belongs to `auth.uid()` on insert (the denormalized `user_id` plus RLS on the FK target is sufficient for reads; insert policies check `user_id = auth.uid()` and the API layer only inserts slices for a document the caller owns).

**Triggers:** `set_updated_at()` on `documents`, `reading_progress`, `user_settings`. `handle_new_user()` trigger on `auth.users` insert creates a default `user_settings` row.

**Storage:** private bucket `originals`, max 50 MB, allowed MIME types `application/pdf`, `application/vnd.openxmlformats-officedocument.wordprocessingml.document`, `text/plain`. Path convention `{user_id}/{document_id}/original.{ext}`. Storage policies allow select/insert/delete only when `(storage.foldername(name))[1] = auth.uid()::text`. Engine access is always via a 60-second signed URL generated server-side with the service role.

**Progress write path:** one Postgres function `advance_progress(p_document_id uuid, p_completed_idx int)` (`security invoker`) inserts/updates `reading_progress` (`current_slice = greatest(current_slice, p_completed_idx + 1)`, `completed_slices = completed_slices + 1`) and inserts into `slice_completions` with `on conflict do nothing` (only count when inserted). This keeps checkpoint writes atomic.

**Settings sync:** local-first. Theme is written to `localStorage` immediately (no flash). Logged-in changes are debounced (500ms) to `user_settings`; on login, server settings hydrate the provider once. Before login, defaults + localStorage apply.

---

## 6. Engine specification (`apps/engine`)

### 6.1 Contract

`ProcessedDocument` (response of all three processors):

```json
{
  "title": "string (1..300 chars)",
  "author": "string | null",
  "site_name": "string | null",
  "source_type": "url | pdf | docx | text",
  "source_url": "string | null",
  "language": "en | ur | und",
  "direction": "ltr | rtl",
  "word_count": 1234,
  "est_minutes": 6,
  "slices": [
    { "idx": 0, "html": "<p>…</p>", "word_count": 640, "est_minutes": 12, "start_heading": "Section title | null" }
  ]
}
```

**Endpoints** (all except `/health` require `Authorization: Bearer ${ENGINE_API_KEY}`; constant-time compare):

| Route | Body | Notes |
|---|---|---|
| `GET /health` | — | `{ "status": "ok", "version": "1.0.0" }`, no secrets, rate-light |
| `POST /process/url` | `{ "url": string }` | Engine fetches the URL itself (SSRF-safe). |
| `POST /process/file` | `{ "url": string, "filename": string }` | `url` is a short-lived signed Storage URL; engine downloads it, enforces size cap, picks parser by extension + content sniff. |
| `POST /process/text` | `{ "text": string, "title"?: string }` | Pasted text, 1..200,000 chars. |

**Error envelope** (all non-2xx): `{ "error": { "code": "...", "message": "user-safe sentence" } }`

| Code | HTTP | When |
|---|---|---|
| `INVALID_URL` | 400 | Malformed/unsupported scheme |
| `BLOCKED_HOST` | 400 | Private/loopback/link-local/metadata IP at any hop |
| `FETCH_FAILED` | 502 | Upstream timeout, DNS failure, non-2xx, too many redirects |
| `UNSUPPORTED_TYPE` | 415 | Content-Type/extension not allowed |
| `TOO_LARGE` | 413 | Over byte/page/character limits |
| `UNREADABLE` | 422 | Encrypted/garbled PDF, scanned PDF with no text, empty extraction |
| `PARSE_FAILED` | 422 | Parser crashed on malformed input |
| `PAYLOAD_INVALID` | 422 | Pydantic validation |

### 6.2 URL pipeline (`services/scraper`)

1. Validate URL: `http`/`https` only, no embedded credentials, hostname present, port in {80,443,8080,8443} or default.
2. Resolve DNS and reject if **any** resolved address is not globally routable (use `ipaddress.is_global`, and reject explicitly the metadata IP `169.254.169.254`). Re-checks after **every** redirect.
3. Fetch with `httpx.AsyncClient(follow_redirects=False)`; follow up to **5** redirects manually, re-validating each hop (SSRF-safe redirects — the current code rejects all redirects, which breaks most real links).
4. Limits: 15s timeout, 5 MB body, 200,000 extracted characters; accept `text/html`, `application/xhtml+xml`, `text/plain`; decode per charset header with UTF-8 fallback.
5. Extract main content with **trafilatura** (`output_format="html"`, favor precision). Fallback: BeautifulSoup main/article/body pass that removes `script, style, nav, header, footer, aside, form, iframe, noscript, svg, figure` (keep figure if it has an image+figcaption) and boilerplate attributes.
6. Resolve relative `href`/`src` to absolute. Drop images with non-http(s) URLs.
7. Derive metadata: title (trafilatura → `<title>` → hostname, trimmed to 300 chars), author/site_name when available, language/direction (§6.4).
8. Sanitize HTML (§6.5). Word count from extracted text. Slice (§6.6).

### 6.3 File pipelines

**PDF** — PyMuPDF (`pymupdf`). Reject if encrypted (unless it opens with empty password; then proceed), > 500 pages or > 50 MB → `TOO_LARGE`. If extracted text < 200 non-whitespace chars → `UNREADABLE` ("This PDF looks like a scan. Try a text-based PDF."). Build blocks per page from `page.get_text("dict")`: group spans into lines → paragraphs by vertical gap; classify headings by font size relative to the body size (ratio ≥ 1.35 → h2, ≥ 1.6 → h1; max h3), emit sanitized `<h1..h3>/<p>/<li>` HTML. Page numbers are not emitted. Title from PDF metadata or filename without extension. Language per §6.4.

**DOCX** — python-docx or `mammoth` (`convert_to_html`) for semantic HTML; reject `.docm` and > 25 MB; sanitize; title from core properties or filename. Heading styles map to `<h1>..<h4>`; tables allowed; images dropped in v1.

**Text** — normalize newlines, split on blank lines into paragraphs, escape HTML, wrap in `<p>`; title = provided title or first non-empty line ≤120 chars (removed from body); 200,000-char cap.

### 6.4 Language and direction

Count Arabic-script letters (`\u0600-\u06FF`, `\u0750-\u077F`, `\uFB50-\uFDFF`, `\uFE70-\uFEFF`) vs Latin letters (`A-Za-z`). If Arabic-script letters ≥ 20% of all letters → `language = "ur"`, `direction = "rtl"`. Else if Latin letters present → `language = "en"`, `direction = "ltr"`. Else `language = "und"`, `direction = "ltr"`. (Deterministic, dependency-free, good enough; extends to `ar`/`fa` later.)

### 6.5 Sanitization allowlist

`nh3` (Rust ammonia bindings) with tags:
`p, h1, h2, h3, h4, h5, h6, ul, ol, li, blockquote, pre, code, em, strong, b, i, a, img, hr, br, figure, figcaption, table, thead, tbody, tr, th, td, sup, sub`
Attributes: `a[href, title]` (http/https/mailto only; forced `target="_blank" rel="noopener noreferrer nofollow"`), `img[src, alt, title]` (http/https only), `figure/table` none. Drop everything else. `html` and `body` allowed only as wrappers (stripped before slicing). `rich link` URLs are validated after HTML parsing.

The reader renders stored slice HTML with `dangerouslySetInnerHTML`, so **engine sanitization is the trust boundary** and must be covered by XSS tests (`<script>`, `onerror`, `javascript:`, `data:` URLs, `<iframe>`, `<style>`, SVG).

### 6.6 Slicing algorithm (`services/slicer`)

**Input:** ordered top-level HTML blocks (from sanitized output), each with text word count. Atomic blocks = `pre`, `table`, `figure`, `blockquote`; normal blocks = `p`, headings, `ul/ol`. Heading blocks are never orphaned at slice start and always travel with the block that follows them.

**Reading speed:** 230 wpm Latin; 160 wpm Urdu/Nastaliq (slower visual decoding). Block seconds = `words / wpm * 60`.

**Constants:** `TARGET_SECONDS = 600` (10 min), `MAX_SECONDS = 900` (15 min), `HARD_CHUNK_SECONDS = 300` (5 min) for oversized paragraph splitting.

1. Walk blocks, accumulating seconds in the current slice.
2. **Close a slice** when adding the next block would exceed `TARGET_SECONDS`, unless the next block is a heading that can start the next slice cleanly; prefer closing *before* an upcoming heading if the current slice is already ≥ 7 min (420s). If adding the next block would exceed `MAX_SECONDS`, close immediately at the boundary.
3. If a single **atomic** block alone exceeds `MAX_SECONDS`, keep it whole in its own slice (never split code/tables).
4. If a single **normal paragraph/heading** exceeds `MAX_SECONDS`, split its text at sentence boundaries into greedy chunks of ≈`HARD_CHUNK_SECONDS` and wrap each chunk in the same tag; keep sentence punctuation; never split inside a word or inline element.
5. `start_heading` = nearest preceding heading's text (or null). Slice `est_minutes = max(1, round(seconds / 60))`. Document `est_minutes = sum(slice minutes)`.
6. A document with total ≤ `TARGET_SECONDS` is one slice.

Slicing is deterministic and pure — unit tests cover: short doc, 30-min doc, Urdu doc, giant paragraph, giant code block, headings at boundaries, HTML entity/word counting.

### 6.7 Limits summary

| Limit | Value |
|---|---|
| URL fetch timeout / redirects / body | 15s / 5 hops / 5 MB |
| Extracted characters (URL/text) | 200,000 |
| PDF | 50 MB, 500 pages |
| DOCX | 25 MB |
| Engine concurrency | Semaphore of 4 heavy parse jobs per worker (prevents memory spikes) |

---

## 7. Web application

### 7.1 Routes

| Route | Access | Purpose |
|---|---|---|
| `/` | Public | Landing → sign in / open library |
| `/login`, `/register` | Public (redirect to `/dashboard` if signed in) | Email+password auth; show confirm-email state |
| `/auth/callback` | Public | Exchange Supabase code for session; redirect to `next` param (whitelisted relative paths only) |
| `/dashboard` | Auth | Library: import, progress cards, continue reading, delete, search box (title filter v1) |
| `/reader/[id]` | Auth (owner only) | Slice reader, checkpoints, controls drawer, progress persistence |
| `/settings` | Auth | Theme, reading typography (also available in reader), account email, sign out |
| `/api/health` | Public | Checks engine reachability (`/health`) |

`middleware.ts`: refresh Supabase session cookies; redirect unauthenticated `/dashboard|/reader|/settings` to `/login?next=…`; redirect authenticated `/login|/register` to `/dashboard`. Supabase client helpers: `lib/supabase/client.ts` (browser), `lib/supabase/server.ts` (cookies server component/route handler), `lib/supabase/middleware.ts`.

### 7.2 API route handlers (all Node runtime, Zod-validated, error envelope `{error:{code,message}}`)

| Route | Does |
|---|---|
| `POST /api/import/preview` | Auth. Body union: `{kind:'url',url}` / `{kind:'text',title?,text}` / `{kind:'file',path,filename}`. Calls engine (`ENGINE_URL`, Bearer `ENGINE_API_KEY`, 60s timeout), returns `{preview: ProcessedDocument, previewToken: string}`. Never persists. `previewToken` = base64url(JSON payload) + `.` + HMAC-SHA256 signature with `IMPORT_SIGNING_SECRET`; payload includes `userId`, `exp` (now + 30 min), and the full engine result. `preview` is for display only. |
| `POST /api/import/uploads` | Auth. Body `{filename, contentType, size}`. Validates type/size. Inserts `documents` row (`status:'pending'`, `storage_path:{uid}/{docId}/original.{ext}`), returns `{documentId, path, uploadUrl, token}` (Supabase signed upload URL; upsert false). |
| `POST /api/documents/[id]/process` | Auth+owner. Signs a 60s download URL for `storage_path`, calls engine `/process/file`, persists metadata + slices in one transaction-ish sequence (insert slices; update doc to `ready` or `failed` with `error_message`), returns document summary. |
| `POST /api/documents` | Auth. Body `{previewToken: string}`. Verifies HMAC signature, `exp`, and `userId === session user`; inserts document + slices **from the signed payload only** (never from a client-supplied preview); returns `{id}`. Rejects `source_type` `pdf/docx` (those go through upload flow). |
| `GET /api/documents` | Auth. Returns own documents ordered by `updated_at desc` with progress derived from `reading_progress` (`LEFT JOIN`). |
| `GET /api/documents/[id]` | Auth+owner. Returns document + ordered slices + progress. 404 for non-owner. |
| `DELETE /api/documents/[id]` | Auth+owner. Deletes storage object if any, then row (cascade slices/progress). |
| `POST /api/documents/[id]/progress` | Auth+owner. Body `{completedSlice: int}` → calls `advance_progress`; returns new progress. |
| `GET /api/settings`, `PUT /api/settings` | Auth. Read/upsert own `user_settings`; Zod clamps ranges. |

Document processing timeout: set `export const maxDuration = 60` on process/preview routes and note Vercel plan limits; if a PDF exceeds it, return `PROCESSING_TIMEOUT` ("This document took too long to process.") rather than a hung UI.

### 7.3 Import flows

- **URL / text:** Dashboard import panel → preview (`/api/import/preview`) → preview card shows title, language, read time, slice count, first 200 chars → "Add to library" (`POST /api/documents` with the `previewToken` from the preview response) → reader or dashboard.
- **File:** file picker (drag/drop or browse) → validate extension/size client-side → `POST /api/import/uploads` → `PUT` file to `uploadUrl` with progress → `POST /api/documents/[id]/process` → reader. Errors leave the draft visible in the library with a message and Delete action. Browser never sends file bytes through Vercel.
- Limits mirrored in UI copy: PDF ≤ 50 MB, DOCX ≤ 25 MB, URL/text ≤ 200k chars. MIME + magic bytes validated server-side (PDF `%PDF-`, DOCX zip with `word/document.xml`).

### 7.4 Reader behavior

- Loads one slice at a time at `current_slice`; progress bar + "Slice N of M · ~X min left in session".
- Reading content rendered `dir` from document, with `unicode-bidi: plaintext` on prose. Images lazy-loaded but never block first paint.
- At the end of a slice: checkpoint card ("Session complete · Continue to next slice" / final "Finish document"). Clicking calls the progress endpoint, marks the current slice complete, and advances. Going back is allowed with Previous and never un-completes a slice.
- **Progress semantics:** `current_slice` is the furthest slice the reader has advanced to (`greatest` on server); `slice_completions` only ever grows. Re-visiting an earlier slice and advancing again does not double-count or regress progress.
- **Keyboard:** `n` (or `ArrowRight`) triggers the same checkpoint action as the "Continue" button — no scroll gating; pressing it on an earlier already-completed slice simply returns to the furthest slice. `p` (or `ArrowLeft`) views the previous slice without changing progress. `t` cycles theme, `+`/`-` font size, `f` focus mode (chrome hides, reappears on mouse move / `Esc`), `[`/`]` line width, `?` shortcuts help. All shortcuts are ignored while focus is in an `input`, `textarea`, `select`, or `contenteditable` element.
- **Focus mode:** header/back/controls fade out; small progress hairline remains.
- **RTL:** when `direction==='rtl'`, apply Urdu font/line-height defaults and mirror navigation chevrons; use logical CSS properties (`me-*`, `ms-*`, `text-start`) so layout flips without duplicated styles.
- **Settings drawer:** theme, reading font (Auto + 4 EN + 2 UR options, grouped), size, line-height, width, images toggle. Changes update immediately and persist locally; logged-in debounce-sync to `user_settings`. `Auto` uses Literata for `en`/`und`, Noto Nastaliq Urdu for `ur`.
- **Error/loading:** skeleton while fetching, explicit "Document not found", retry on failed network, offline banner.

### 7.5 Theme implementation (foundation for Milestone 0)

- Tokens live in `apps/web/lib/theme/tokens.ts` (`THEMES`, `THEME_NAMES`, labels) and mirrored as CSS custom properties under `[data-theme='…']` in `globals.css` (Tailwind colors read `var(--color-*)`). A test asserts CSS and TS stay in sync.
- Pre-paint script in `<head>` sets `document.documentElement.dataset.theme` from `localStorage['kradle-theme']`, falling back to `prefers-color-scheme` (`dark` → `charcoal`, else `paper`). `<html suppressHydrationWarning>`.
- `ThemeProvider` (client) exposes `useTheme()`: `{ theme, setTheme }`; updates `dataset.theme`, `localStorage`, and (when signed in) debounced sync. `setTheme` also updates `<meta name="theme-color">` for mobile browser chrome.
- `ThemeSwitcher`: native radio group (accessible, keyboard-usable) with 4 swatches rendered from `THEMES`.

---

## 8. Security & privacy checklist

- [ ] All tables have RLS enabled + forced; policies tested with two different users (user B gets 0 rows / 403 on user A's ids).
- [ ] `SUPABASE_SECRET_KEY` (service-role equivalent) and `ENGINE_API_KEY` only in server env; never `NEXT_PUBLIC_`; grep CI guard.
- [ ] Engine routes require bearer key; `/health` leaks nothing.
- [ ] SSRF: DNS resolve + `is_global` check before connect and at every redirect hop; no credentialed URLs; allowed ports only.
- [ ] Uploads: signed URL with content-type + size constrained; extension + magic-byte sniffing; storage bucket MIME list.
- [ ] Sanitization allowlist enforced in engine; XSS test corpus passes.
- [ ] No raw HTML from users or remote pages rendered without engine sanitize; links get `rel="noopener noreferrer nofollow"`.
- [ ] Documents are only persisted from an HMAC-verified `previewToken` (or direct engine result in the file-process route); a tampered/expired/cross-user preview token is rejected with 400/403 and tested.
- [ ] CSP header via Next `headers()`: `default-src 'self'`; `script-src` allows inline only for the theme boot script (nonce or hash); `img-src 'self' https: data:`; `connect-src` Supabase + self; `frame-ancestors 'none'`; plus `X-Content-Type-Options`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`.
- [ ] Auth redirect (`next` param) restricted to relative paths starting with `/` and not `//`.
- [ ] Per-user import quota/rate limit (e.g. 20 imports per 10 minutes, counted in Postgres) + request size limits.
- [ ] No document content in logs; errors logged with id + code only.
- [ ] Deleting a document removes DB rows (cascade) and stored original.
- [ ] Dependency audit (`npm audit --omit=dev`, `pip-audit`) in CI (non-blocking warning acceptable at first).

---

## 9. Deployment & operations

**Environments:** local (Supabase CLI + Vercel/next dev + uvicorn), production (Supabase Cloud free/pro, Vercel Hobby, Fly.io/Render free-ish). No separate staging in v1; preview deployments on Vercel use a dev Supabase project only if configured, else skip.

**Env vars**

| Var | Where | Notes |
|---|---|---|
| `NEXT_PUBLIC_SUPABASE_URL` | web (public) | |
| `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | web (public) | Supabase publishable key (`sb_publishable_…`) |
| `SUPABASE_SECRET_KEY` | web server only | Supabase secret key (`sb_secret_…`), replacing the legacy service-role key; signing storage URLs |
| `SUPABASE_JWKS_URL` | web server | session JWT verification via JWKS |
| `NEXT_PUBLIC_SITE_URL` | web | auth redirect base |
| `ENGINE_URL` | web server | e.g. `https://kradle-engine.fly.dev` |
| `ENGINE_API_KEY` | web server + engine | shared secret, 32+ random bytes |
| `IMPORT_SIGNING_SECRET` | web server only | HMAC key for preview tokens, 32+ random bytes |
| `ENGINE_PORT` | engine | default 8000 |

**Engine container:** `apps/engine/Dockerfile` (python:3.12-slim, non-root user, install requirements, `uvicorn app.main:app --host 0.0.0.0 --port $ENGINE_PORT`), healthcheck `/health`. Fly.io `fly.toml` in `apps/engine/` (shared-cpu-1x, 512MB–1GB; PyMuPDF needs room), `min_machines_running = 1` to avoid cold-start surprises on first import. Render is the documented alternative.

**Supabase keepalive:** GitHub Action cron every 3 days queries a lightweight table via REST (`/rest/v1/user_settings?select=user_id&limit=1` with anon key) so the free project does not pause from inactivity. Document that upgrading to Pro removes the need.

**CI (GitHub Actions):**
- `web`: `npm ci`, `npm run lint`, `npx tsc --noEmit`, `npm test`, `npm run build` (with dummy public env values).
- `engine`: Python 3.12, `pip install -r requirements.txt -r requirements-dev.txt`, `pytest`.
- Optional job: Playwright critical path against a preview deployment (manual trigger at first).

**Devcontainer:** add `docker-in-docker` feature (Supabase CLI needs Docker) and document `supabase start`; ports 3000, 8000, 54321–54329 forwarded. Post-create installs web deps + engine venv (works on Linux container; local Windows has no Python → use Codespaces).

**Operations:** `/api/health` + Fly health checks; Sentry optional later (not v1); Supabase daily backups on free tier; keep a `docs/runbook.md` note for rotating `ENGINE_API_KEY` and restoring from backup (one page).

---

## 10. Testing & quality

- **Engine (pytest, pytest-asyncio, respx):** unit tests per pipeline stage with HTML/PDF/DOCX fixtures stored in `apps/engine/tests/fixtures/`; SSRF table tests (localhost, 10.x, 169.254.169.254, redirect to private, too many redirects); sanitizer XSS corpus; slicer algorithm cases; word/time calculations; auth header required (401).
- **Web (Vitest + Testing Library):** theme tokens + contrast ratios (AA assertions in §4.1); CSS↔TS token sync; ThemeProvider/ThemeSwitcher; Zod schemas; settings merge; reader slice/keyboard logic extracted into pure functions; API handlers with mocked Supabase/engine clients.
- **RLS tests (SQL via `supabase test db` / pgTAP or a small pytest hitting local Supabase with anon user JWTs):** two users cannot read/update/delete each other's documents, slices, progress, settings; storage path policy denies cross-user access.
- **E2E (Playwright, Milestone 4):** register/login → paste text import → preview → save → read slice 1 → checkpoint → reload → resume at slice 2 → switch theme → settings persist. Run against local Supabase + engine.
- **A11y:** keyboard-only pass of reader and import; theme contrast table; Playwright axe check on landing, dashboard, reader, settings (no serious violations).
- **CI** as §9. A task is done when its tests pass and `npm run build` is green.

---

## 11. Milestones

Each milestone leaves working, testable software. Detailed step-by-step plans are written per milestone under `docs/superpowers/plans/` just before implementation.

### Milestone 0 — Design system foundation *(plan written: `2026-12-28-foundation-design-system.md`)*
Tokens + contrast guard, CSS theme variables, Tailwind semantic colors, fonts via `next/font`, ThemeProvider with no-FOUC boot script, accessible ThemeSwitcher on `/settings`, existing pages migrated to semantic tokens, Vitest/RTL configured. No backend.
**Done when:** theme switch persists across reload with no flash; all contrast tests pass; `npm test`, `lint`, `tsc`, `build` green.

### Milestone 1 — Engine v1: extract, sanitize, slice
Pydantic schemas + structured errors; SSRF-safe redirecting fetch; trafilatura URL extraction; PDF, DOCX, text pipelines; script-based language/direction; nh3 sanitizer; slicer; engine auth; semaphore; Dockerfile; full pytest suite with fixtures; live check via `/docs`.
**Done when:** real articles, a text PDF, a DOCX, a pasted Urdu article, and a scanned PDF (clear `UNREADABLE`) all behave per §6; SSRF/XSS tests pass.

### Milestone 2 — Supabase + accounts + library/import
Supabase local + migrations (schema, RLS, triggers, `advance_progress` RPC, bucket policies); `@supabase/ssr` clients + middleware; login/register/callback/sign-out; settings hydration/sync (theme already local-first); API routes in §7.2; dashboard library with progress/delete; import panel flows (URL/text preview→save; file signed upload→process); free-tier keepalive; `.env.example`, README and diagram use Supabase throughout; devcontainer Docker feature.
**Done when:** two real accounts cannot see each other's data (RLS tests); a user can register, import all four source types, see the library, delete a document, and sign out/in.

### Milestone 3 — The reader
Reader route loading doc/slices/progress; render slice HTML with document `dir`; Urdu typography rules; progress bar + checkpoint card + `advance_progress`; resume from `current_slice`; settings drawer (theme, font auto/override, size, line-height, width, images) with local + synced persistence; keyboard shortcuts; focus mode; RTL mirroring; `KradleMark` currentColor logo; error/loading/empty states; onboarding sample article(s) in EN and UR for new users.
**Done when:** the E2E flow from a fresh account through checkpoint + reload resume works locally; contrast + a11y checks pass on the reader; RTL Urdu screenshot review looks correct (no clipped Nastaliq).

### Milestone 4 — Hardening, deployment, launch polish
Playwright critical-path test; a11y sweep; security checklist complete (rate limit, CSP, headers, audit); OG metadata + social image; README rewrite with screenshots/GIF, architecture diagram, setup for Codespaces/local, live URL; CI workflows; deploy web + engine + Supabase migrations; keepalive action; runbook; optional: PWA offline cache of current slice, TTS, highlights.
**Done when:** a stranger can use the deployed URL end-to-end; CI is green on `dev` and `main`; the security checklist in §8 is fully checked.

### Backlog (post-v1)
Highlights & notes; text-to-speech (Web Speech); EPUB; offline PWA reading + sync; full-text library search; reading stats page (streaks, minutes, completions); share read-only links; Google OAuth; Jameel Noori Nastaliq (license permitting); dark-mode per-theme auto switch by time of day; bulk import.

---

## 12. Risks & open items

| Risk | Mitigation |
|---|---|
| Supabase free project pauses after ~7 days idle | GitHub Action keepalive; upgrade to Pro before public demo if possible |
| Vercel function duration/body limits on large files | Files bypass Vercel body limit via Storage signed upload; engine does parsing; `maxDuration` set; long PDFs may still time out → surface clean `PROCESSING_TIMEOUT`; async job queue is a backlog upgrade |
| Large PDF memory usage on small engine VM | 50 MB / 500-page caps + semaphore of 4; start with 1 GB machine |
| Nastaliq rendering clipping/overflow | No fixed heights/overflow hidden on prose; Urdu line-height/size rules; visual test fixture in EN+UR |
| Jameel Noori license | Excluded from v1 until verified; Noto Nastaliq Urdu + Lateef cover Urdu |
| Engine downtime leaks to UI | `/api/health`, clear 503 message "Processing engine is unavailable, try again shortly"; Fly min machines 1 |
| Solo-dev scope creep | Milestones above are sequential; backlog is explicitly post-v1 |

**Repo cleanup status:** Supabase clients live in `apps/web/lib/supabase/`; `.env.example`, `README.md`, `CONTRIBUTING.md`, and diagrams use Supabase throughout. The legacy bundled font file was removed when switching to `next/font`.
