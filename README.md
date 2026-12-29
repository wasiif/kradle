<div align="center">

# 📖 Kradle

### *A calmer place to read.*

**An ergonomic, distraction-free multi-format reading platform designed for focused long-form reading.**

<br>

[![Next.js](https://img.shields.io/badge/Next.js-14-black?style=for-the-badge\&logo=next.js\&logoColor=white)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688?style=for-the-badge\&logo=fastapi\&logoColor=white)](https://fastapi.tiangolo.com/)
[![Supabase](https://img.shields.io/badge/Supabase-Backend-3ECF8E?style=for-the-badge\&logo=supabase\&logoColor=white)](https://supabase.com/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3.4-06B6D4?style=for-the-badge\&logo=tailwindcss\&logoColor=white)](https://tailwindcss.com/)
[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge\&logo=python\&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](LICENSE)

<br>

[✨ Features](#-features) •
[🏗 Architecture](#-system-architecture) •
[📖 Reader](#-the-reading-experience) •
[🚀 Setup](#-getting-started) •
[🗄 Database](#-database-schema) •
[🌿 Git](#-git-workflow)

</div>

---

<div align="center">

> **The web is built to make you scroll.**
> **Kradle is built to help you read.**

</div>

---

## 📌 About The Project

**Kradle** is a modern multi-format reading platform built around one simple idea:

> **Digital reading should feel as comfortable as opening a good book.**

The modern web is full of advertisements, pop-ups, cookie banners, distracting sidebars, inconsistent typography, and endless scrolling.

Kradle removes that noise and turns digital content into a focused reading experience.

It supports:

* 🌐 Web article URLs
* 📄 PDF documents
* 📝 DOCX documents
* 🌍 English content
* اردو **Urdu / RTL content**

The platform extracts and normalizes content, applies customizable typography, and divides long-form material into manageable reading sessions.

The name **Kradle** is inspired by the traditional *cradle / lectern* used to hold and elevate books for a more comfortable reading posture.

Kradle applies that philosophy to digital reading:

**Elevate the content. Remove the clutter. Focus on the words.**

---

# ✨ Features

## 🧹 Distraction-Free Reader Canvas

Transform cluttered web content into a clean reading environment.

* Removes unnecessary page elements
* Focuses on the main article content
* Optimized reading width
* Comfortable line lengths
* Clean typography
* Minimal visual distractions

The reader canvas intentionally keeps the content narrow and readable instead of stretching text across the entire screen.

---

## ✂️ Smart Session Slicing

Long documents can feel overwhelming when presented as one massive block.

Kradle automatically divides long-form content into realistic reading sessions.

### Session Flow

```text
┌──────────────────────────┐
│       FULL ARTICLE       │
│                          │
│     20,000+ words        │
└────────────┬─────────────┘
             │
             ▼
      ✂️ SESSION SLICER
             │
     ┌───────┼───────┐
     ▼       ▼       ▼
   10–15   10–15   10–15
   mins    mins    mins
     │       │       │
     ▼       ▼       ▼
 Session  Session  Session
   01       02       03
```

Each session provides a natural checkpoint so readers can stop and return later without losing their place.

---

## 🌍 Native English + Urdu Typography

Kradle treats multilingual reading as a first-class feature.

### English

Supported reading fonts include:

* Literata
* Merriweather
* Inter

### Urdu

Kradle supports:

* Noto Nastaliq Urdu
* Right-to-left text direction
* RTL-aware layouts
* Native Urdu typography
* Comfortable Nastaliq rendering

Example:

```text
English

Knowledge becomes meaningful
when we make time to understand it.


اردو

علم اس وقت بامعنی بنتا ہے
جب ہم اسے سمجھنے کے لیے وقت نکالتے ہیں۔
```

---

## 🎨 Four Ergonomic Display Themes

Kradle provides four reading environments.

| Theme            | Description                    |
| ---------------- | ------------------------------ |
| 📄 **Paper**     | Clean light reading mode       |
| 🟤 **Sepia**     | Warm, book-inspired appearance |
| 🌑 **Charcoal**  | Soft dark reading mode         |
| ⚫ **OLED Black** | True black dark mode           |

Readers can switch between themes depending on their environment and preference.

---

## 🔤 Advanced Typography Controls

Reading should adapt to the reader.

Kradle provides controls for:

* Font family
* Font size
* Line spacing
* Reading theme
* Text direction
* Language-specific typography

---

## 📚 Unified Library

All reading material lives in one place.

```text
                    📚 KRADLE LIBRARY
                           │
             ┌─────────────┼─────────────┐
             │             │             │
             ▼             ▼             ▼
         🌐 Articles    📄 PDFs       📝 DOCX
             │             │             │
             └─────────────┼─────────────┘
                           │
                           ▼
                    📖 Reader Canvas
                           │
                           ▼
                    📊 Reading Progress
```

Users can:

* Import articles
* Upload documents
* Search their library
* Track reading progress
* Resume previous sessions
* Manage reading preferences

---

# 🧠 The Philosophy

Kradle is not designed to make users consume **more** content.

It is designed to make reading **more intentional**.

### Traditional Web Reading

```text
Website
   │
   ├── Advertisements
   │
   ├── Pop-ups
   │
   ├── Cookie banners
   │
   ├── Sidebars
   │
   ├── Related articles
   │
   ├── Notifications
   │
   └── Infinite scrolling
              │
              ▼
         😵 Distraction
```

### Kradle

```text
Web / PDF / DOCX
       │
       ▼
Content Extraction
       │
       ▼
Content Cleaning
       │
       ▼
Text Normalization
       │
       ▼
Typography Engine
       │
       ▼
Session Slicing
       │
       ▼
Focused Reading
       │
       ▼
       📖
```

---

# 🏗 System Architecture

Kradle uses a decoupled architecture separating the frontend, application services, and Python processing engine.

```mermaid
flowchart TD

    USER["👤 User"]

    BROWSER["🌐 Browser"]

    NEXT["⚡ Next.js 14<br/>App Router"]

    SUPABASE["☁️ Supabase"]

    AUTH["🔐 Authentication"]

    DB[("🗄 Database")]

    STORAGE[("📦 Storage")]

    FASTAPI["🐍 FastAPI<br/>Processing Engine"]

    SCRAPER["🌐 Web Article<br/>Scraper"]

    PDF["📄 PDF<br/>Parser"]

    DOCX["📝 DOCX<br/>Parser"]

    CLEANER["🧹 Content<br/>Cleaner"]

    SLICER["✂️ Session<br/>Slicing"]

    USER --> BROWSER
    BROWSER --> NEXT

    NEXT --> SUPABASE
    NEXT --> FASTAPI

    SUPABASE --> AUTH
    SUPABASE --> DB
    SUPABASE --> STORAGE

    FASTAPI --> SCRAPER
    FASTAPI --> PDF
    FASTAPI --> DOCX

    SCRAPER --> CLEANER
    PDF --> CLEANER
    DOCX --> CLEANER

    CLEANER --> SLICER
```

---

# 🔄 Content Processing Pipeline

Every imported document passes through the processing pipeline.

```mermaid
flowchart LR

    A["🌐 Article URL"]
    B["📄 PDF"]
    C["📝 DOCX"]

    D["🐍 FastAPI"]

    E["🔍 Extract"]

    F["🧹 Clean"]

    G["📖 Normalize"]

    H["✂️ Slice"]

    I["💾 Store"]

    J["📚 Reader"]

    A --> D
    B --> D
    C --> D

    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
    I --> J
```

---

# 📖 The Reading Experience

The reader is built around three things:

```text
              ┌─────────────────────┐
              │     KRADLE READER   │
              └──────────┬──────────┘
                         │
          ┌──────────────┼──────────────┐
          │              │              │
          ▼              ▼              ▼
      📖 Content      🎨 Controls    📊 Progress
          │              │              │
          │              ├── Theme       │
          │              ├── Font        │
          │              ├── Size        │
          │              └── Spacing     │
          │                             │
          └─────────────────────────────┘
```

The interface stays secondary.

The content stays primary.

---

# 🎨 Reading Themes

## 📄 Paper

A clean, traditional document-like reading environment.

```text
┌─────────────────────────────────────┐
│                                     │
│              PAPER                  │
│                                     │
│     Clean • Light • Familiar        │
│                                     │
└─────────────────────────────────────┘
```

---

## 🟤 Sepia

A warmer environment inspired by physical books.

```text
┌─────────────────────────────────────┐
│                                     │
│              SEPIA                  │
│                                     │
│       Warm • Soft • Book-like       │
│                                     │
└─────────────────────────────────────┘
```

---

## 🌑 Charcoal

A softer dark reading environment.

```text
┌─────────────────────────────────────┐
│                                     │
│            CHARCOAL                 │
│                                     │
│          Soft Dark Mode             │
│                                     │
└─────────────────────────────────────┘
```

---

## ⚫ OLED Black

A true-black reading environment.

```text
┌─────────────────────────────────────┐
│                                     │
│               OLED                  │
│                                     │
│          True Black Mode            │
│                                     │
└─────────────────────────────────────┘
```

---

# ✂️ Smart Session Slicing

Instead of forcing users through one enormous document:

```text
ONE MASSIVE DOCUMENT

██████████████████████████████████████
██████████████████████████████████████
██████████████████████████████████████
██████████████████████████████████████
██████████████████████████████████████
██████████████████████████████████████
```

Kradle turns it into:

```text
┌─────────────────────────┐
│       SESSION 01        │
│                         │
│        ~10–15 min       │
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│       SESSION 02        │
│                         │
│        ~10–15 min       │
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│       SESSION 03        │
│                         │
│        ~10–15 min       │
└────────────┬────────────┘
             │
             ▼
           ...
```

This creates natural stopping points without losing the overall reading flow.

---

# 📂 Project Structure

```text
kradle/
│
├── apps/
│   │
│   ├── web/
│   │   │
│   │   ├── app/
│   │   │   ├── (auth)/
│   │   │   │   ├── login/
│   │   │   │   └── register/
│   │   │   │
│   │   │   ├── dashboard/
│   │   │   │
│   │   │   ├── reader/
│   │   │   │   └── [id]/
│   │   │   │
│   │   │   └── api/
│   │   │
│   │   ├── components/
│   │   │   ├── dashboard/
│   │   │   ├── reader/
│   │   │   ├── settings/
│   │   │   └── ui/
│   │   │
│   │   ├── lib/
│   │   │   ├── supabase/
│   │   │   ├── theme/
│   │   │   └── utils/
│   │   │
│   │   ├── styles/
│   │   │
│   │   └── public/
│   │
│   │
│   └── engine/
│       │
│       ├── app/
│       │   ├── api/
│       │   ├── services/
│       │   │   ├── parser/
│       │   │   │   ├── docx_parser.py
│       │   │   │   ├── pdf_parser.py
│       │   │   │   └── text_parser.py
│       │   │   ├── scraper/
│       │   │   │   └── url_scraper.py
│       │   │   ├── document.py
│       │   │   ├── fetcher.py
│       │   │   ├── file_processor.py
│       │   │   └── slicer.py
│       │   └── main.py
│       │
│       ├── tests/
│       ├── Dockerfile
│       ├── requirements.txt
│       └── requirements-dev.txt
│
├── supabase/
│   └── migrations/
│
├── .env.example
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

---

# 🛠 Tech Stack

| Layer               | Technology        | Purpose                            |
| ------------------- | ----------------- | ---------------------------------- |
| ⚡ Frontend          | Next.js 14        | React UI + App Router              |
| 🎨 Styling          | Tailwind CSS 3.4  | Responsive UI + themes             |
| 🐍 Backend          | FastAPI           | Content processing API             |
| 🧠 Processing       | Python            | Parsing, extraction & slicing      |
| ☁️ Backend Services | Supabase          | Auth, Postgres database & storage  |
| 🔐 Authentication   | Supabase Auth     | User authentication                |
| 🗄 Database         | Supabase Postgres | Documents, slices & preferences    |
| 📦 Storage          | Supabase Storage  | Uploaded files                     |
| 🔤 Typography       | Google Fonts      | Reading-focused typography         |
| 🌍 Languages        | English + Urdu    | Multilingual reading               |

---

# 🚀 Getting Started

Follow these steps to run Kradle locally.

## Prerequisites

Make sure you have:

* **Node.js 18.17+**
* **Python 3.12+**
* **npm**
* **Git**
* A **Supabase project** (or local Supabase via the Supabase CLI)

---

# 1️⃣ Clone the Repository

```bash
git clone https://github.com/your-username/kradle.git

cd kradle
```

---

# 2️⃣ Configure Environment Variables

Create the web environment file:

```bash
cp .env.example apps/web/.env.local
```

For the engine, use `apps/engine/.env.example` as a reference and export the
values in the shell that starts uvicorn (the engine reads process environment
variables, not `.env` files). Fill in your project values:

```env
# ==========================================
# Supabase
# ==========================================

NEXT_PUBLIC_SUPABASE_URL=https://your-project-ref.supabase.co
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=your-publishable-key
SUPABASE_JWKS_URL=https://your-project-ref.supabase.co/auth/v1/.well-known/jwks.json

# Server-only. Leave empty in templates; never expose as NEXT_PUBLIC_.
SUPABASE_SECRET_KEY=

# ==========================================
# Web + Engine
# ==========================================

NEXT_PUBLIC_SITE_URL=http://localhost:3000
NEXT_PUBLIC_ENGINE_URL=http://localhost:8000
ENGINE_URL=http://localhost:8000
ENGINE_API_KEY=replace-with-32-byte-random-secret
IMPORT_SIGNING_SECRET=replace-with-32-byte-random-secret

# ==========================================
# Engine
# ==========================================

ENGINE_PORT=8000
ENGINE_ENV=development
```

`SUPABASE_SECRET_KEY` is Supabase's server-only secret key (`sb_secret_…`), the
replacement for the legacy service-role key. Use the same values for
`ENGINE_API_KEY` in the web app and the engine.

> ⚠️ Never commit real credentials, secrets, API keys, or private environment files.

---

# 3️⃣ Start the FastAPI Engine

Open a terminal:

```bash
cd apps/engine
```

Create a virtual environment:

```bash
python -m venv venv
```

### Windows

```bash
venv\Scripts\activate
```

### macOS / Linux

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Set the engine environment and start the development server:

```bash
export ENGINE_API_KEY=replace-with-32-byte-random-secret
uvicorn app.main:app --reload --port 8000
```

The processing engine will run at:

```text
http://localhost:8000
```

Interactive API documentation:

```text
http://localhost:8000/docs
```

---

# 4️⃣ Start the Next.js Frontend

Open a second terminal:

```bash
cd apps/web
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Open:

```text
http://localhost:3000
```

🎉 **Kradle is now running locally.**

---

# ☁️ Supabase Configuration

Create a Supabase project (or run `supabase start` for local development) and configure:

```text
☁️ Kradle Supabase Project
│
├── 🔐 Authentication
│   └── Email + password provider
│
├── 🗄 Postgres (public schema + RLS)
│   ├── documents
│   ├── slices
│   ├── reading_progress
│   ├── slice_completions
│   └── user_settings
│
└── 📦 Storage
    └── originals (private bucket)
```

Apply the SQL migrations from `supabase/migrations/` with `supabase db push`
(or `supabase db reset` for a local project).

Project settings provide the values for `apps/web/.env.local`:

* Project URL → `NEXT_PUBLIC_SUPABASE_URL`
* Publishable key → `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`
* Secret key (server-only) → `SUPABASE_SECRET_KEY`
* JWKS URL → `SUPABASE_JWKS_URL`

For local development with the Supabase CLI, use the local API URL and keys
printed by `supabase start`, and set the Auth site URL to:

```text
http://localhost:3000
```

---

# 🗄 Database Schema

Kradle uses Supabase Postgres with row-level security enabled and forced on
every user table. See `supabase/migrations/` for the authoritative definitions.

| Table | Purpose | Key fields |
| ----- | ------- | ---------- |
| `documents` | Imported items and processing state | `id`, `user_id`, `title`, `author`, `site_name`, `source_type`, `source_url`, `storage_path`, `language`, `direction`, `word_count`, `est_minutes`, `slice_count`, `status`, `error_message` |
| `slices` | Sanitized reading sessions | `id`, `document_id`, `user_id`, `idx`, `html`, `word_count`, `est_minutes`, `start_heading` |
| `reading_progress` | Furthest slice reached per user/document | `user_id`, `document_id`, `current_slice`, `completed_slices`, `updated_at` |
| `slice_completions` | Append-only completed slice log | `user_id`, `document_id`, `slice_idx`, `completed_at` |
| `user_settings` | Per-user reading preferences | `user_id`, `theme`, `reading_font`, `urdu_font`, `font_size`, `line_height`, `line_width`, `show_images`, `updated_at` |

Policies restrict each row to `user_id = auth.uid()`. Uploaded originals live in
the private `originals` bucket at `{user_id}/{document_id}/original.{ext}`, and
the engine receives short-lived signed URLs.

Supported themes:

```text
paper
sepia
charcoal
oled
```

---

# 🔐 Security

Kradle should follow secure application practices.

Recommended practices:

* Never commit `.env` files
* Keep secrets server-side
* Enforce Supabase row-level security (RLS) policies
* Validate uploaded files
* Sanitize extracted HTML
* Validate API requests
* Restrict database access by user
* Use secure authentication sessions

Example `.gitignore`:

```gitignore
# Dependencies
node_modules/
venv/

# Environment
.env
.env.local
.env.*.local

# Next.js
.next/

# Build
dist/

# Python
__pycache__/
*.pyc

# OS
.DS_Store
Thumbs.db
```

---

# 🌿 Git Workflow

Kradle follows a feature-branch development workflow.

```text
                         main
                           │
                           │
                           ▼
                          dev
                           │
             ┌─────────────┼─────────────┐
             │             │             │
             ▼             ▼             ▼
       feature/auth   feature/reader  feature/slicer
             │             │             │
             └─────────────┼─────────────┘
                           │
                           ▼
                          dev
                           │
                           ▼
                          main
```

---

## Branches

### `main`

Stable production-ready code.

### `dev`

Integration and staging branch.

### `feature/*`

Individual feature development.

Examples:

```text
feature/supabase-auth
feature/reader-ui
feature/urdu-fonts
feature/session-slicing
feature/pdf-parser
```

---

# 📌 Development Workflow

Create a feature branch:

```bash
git checkout dev

git pull origin dev

git checkout -b feature/your-feature
```

Make changes and commit:

```bash
git add .

git commit -m "feat: add reader theme controls"
```

Push your branch:

```bash
git push origin feature/your-feature
```

Then open a Pull Request against:

```text
dev
```

At least **one teammate approval** is required before merging.

---

# 📝 Commit Convention

Kradle follows conventional commit-style messages.

| Type       | Usage                    |
| ---------- | ------------------------ |
| `feat`     | New feature              |
| `fix`      | Bug fix                  |
| `docs`     | Documentation            |
| `style`    | Styling / formatting     |
| `refactor` | Code restructuring       |
| `perf`     | Performance improvements |
| `test`     | Tests                    |
| `chore`    | Maintenance              |

Examples:

```bash
git commit -m "feat: add Urdu RTL reader"

git commit -m "fix: prevent duplicate document imports"

git commit -m "docs: update Supabase setup"

git commit -m "style: improve reader typography"
```

---

# 🧩 Core Modules

```text
Kradle
│
├── 🔐 Authentication
│
├── 📚 Library
│   ├── Web Articles
│   ├── PDFs
│   └── DOCX
│
├── 📖 Reader
│   ├── Typography
│   ├── Themes
│   ├── RTL Support
│   └── Reading Progress
│
├── ✂️ Processing Engine
│   ├── Web Extraction
│   ├── PDF Parsing
│   ├── DOCX Parsing
│   └── Session Slicing
│
└── ⚙️ User Preferences
    ├── Theme
    ├── Font
    ├── Font Size
    └── Line Spacing
```

---

# 🔄 Example User Journey

```mermaid
sequenceDiagram

    actor User

    User->>Kradle: Open application

    Kradle->>Supabase: Authenticate user

    Supabase-->>Kradle: Return session

    User->>Kradle: Paste article URL

    Kradle->>FastAPI: Process URL

    FastAPI->>FastAPI: Extract content

    FastAPI->>FastAPI: Clean HTML

    FastAPI->>FastAPI: Normalize text

    FastAPI->>FastAPI: Generate sessions

    FastAPI-->>Kradle: Return processed content

    Kradle->>Supabase: Save document

    Supabase-->>Kradle: Return document ID

    Kradle->>User: Open reader

    User->>Kradle: Read session

    Kradle->>Supabase: Save progress
```

---

# 🎯 Design Principles

## 01 — Content First

The content should always be more visually important than the interface.

## 02 — Less Noise

Every unnecessary element is a potential distraction.

## 03 — Comfortable Reading

Typography, spacing, contrast, and line length matter.

## 04 — Respect Attention

Reading sessions should feel achievable instead of overwhelming.

## 05 — Personalization

Readers should be able to create an environment that works for them.

## 06 — Multilingual by Design

Urdu and RTL support are treated as first-class functionality rather than an afterthought.

---

# 🗺 Roadmap

```text
                         KRADLE
                           │
          ┌────────────────┼────────────────┐
          │                │                │
          ▼                ▼                ▼
      FOUNDATION        READING         PROCESSING
          │                │                │
      Authentication    Themes          Web Extraction
      Supabase Setup    Typography      PDF Parsing
      Library           RTL Support     DOCX Parsing
          │                │             Slicing
          └────────────────┼────────────────┘
                           │
                           ▼
                       EXPERIENCE
                           │
              ┌────────────┼────────────┐
              │            │            │
              ▼            ▼            ▼
          Bookmarks    Highlights     Notes
              │            │            │
              └────────────┼────────────┘
                           │
                           ▼
                         FUTURE
                           │
              ┌────────────┼────────────┐
              │            │            │
              ▼            ▼            ▼
          Offline       PWA          Sync
          Reading       Support      Across Devices
```

### Planned Features

* [ ] Advanced web article extraction
* [ ] Improved PDF parsing
* [ ] DOCX parsing improvements
* [ ] Reading bookmarks
* [ ] Text highlighting
* [ ] Personal notes
* [ ] Better library search
* [ ] Reading statistics
* [ ] Offline reading
* [ ] PWA support
* [ ] Cross-device synchronization

---

# 💡 Why "Kradle"?

The name is inspired by the idea of a **cradle / lectern** — a support used to hold a book at a comfortable angle.

Traditional reading:

```text
                📖
               /│\
              / │ \
             /  │  \
            /   │   \
           ─────┴─────
              READER
```

Kradle brings the same concept into the digital world.

Instead of physically elevating a book,

**Kradle elevates the reading experience.**

---

# 📊 The Kradle Experience

```text
       ┌──────────────────────────────┐
       │                              │
       │          📖 KRADLE           │
       │                              │
       │     Choose what to read      │
       │              ↓               │
       │     Remove the distractions  │
       │              ↓               │
       │      Customize the view      │
       │              ↓               │
       │      Read in small sessions  │
       │              ↓               │
       │        Track progress        │
       │              ↓               │
       │         Read again.          │
       │                              │
       └──────────────────────────────┘
```

---

# 🤝 Contributing

Contributions are welcome.

Before submitting a Pull Request:

1. Create a feature branch.
2. Keep changes focused.
3. Follow the commit convention.
4. Test your changes locally.
5. Update documentation when necessary.
6. Open a Pull Request against `dev`.
7. Wait for teammate review.

For detailed contribution rules, see:

```text
CONTRIBUTING.md
```

---

# 📄 License

This project is licensed under the **MIT License**.

See `LICENSE` for more information.

---

<div align="center">

## 📖 Read Less Distracted.

## Read More Intentionally.

<br>

**Kradle**

*Your digital reading cradle.*

<br>

Made with ❤️ for people who still love to read.

<br>

[⬆ Back to top](#-kradle)

</div>
