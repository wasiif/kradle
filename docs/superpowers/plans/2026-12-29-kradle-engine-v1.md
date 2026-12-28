# Kradle Engine v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship the FastAPI processing engine that turns article URLs, PDFs, DOCX files, and pasted text into sanitized, language-aware, time-sliced `ProcessedDocument` JSON behind bearer authentication.

**Architecture:** FastAPI app with Pydantic contract models, structured `EngineError` handlers, and a thin `/process/*` router. Pure services handle language detection, HTML sanitization, text extraction, and slicing; an async SSRF-safe fetcher feeds URL parsing and signed-URL file downloads; format parsers normalize input to sanitized HTML before one shared assembly path. All heavy `/process/*` calls are gated by a 4-slot semaphore; the app is containerized for Python 3.12.

**Tech Stack:** FastAPI, Uvicorn, Pydantic v2, httpx, trafilatura, BeautifulSoup4, nh3, PyMuPDF, mammoth, pytest, pytest-asyncio, respx.

**Spec:** `docs/superpowers/specs/2026-12-28-kradle-design.md` (§6, §8, §9, §10, Milestone 1)

## Global Constraints

- Python target is 3.12 (Docker/CI); local Windows uses `py`/`venv` (Python 3.14 with pinned wheels verified compatible). All engine commands run from `apps/engine`.
- Dependencies pinned in `requirements.txt`: `fastapi==0.170.1`, `uvicorn[standard]==0.58.0`, `pydantic==2.14.4`, `httpx==0.29.0`, `trafilatura==2.4.0`, `nh3==0.3.8`, `pymupdf==2.3`, `mammoth==1.13.1`, `beautifulsoup4==4.15.0`. Dev: `pytest==9.2.0`, `pytest-asyncio==1.5.0`, `respx==0.23.1`, `python-docx==1.2.0`.
- Engine never gets DB/Storage credentials; only `ENGINE_API_KEY`. All routes except `GET /health` require `Authorization: Bearer <key>` with constant-time compare (`hmac.compare_digest`).
- Error envelope for every non-2xx: `{"error":{"code":"...","message":"user-safe sentence"}}`. Codes/status: `INVALID_URL` 400, `BLOCKED_HOST` 400, `UNAUTHORIZED` 401, `TOO_LARGE` 413, `UNSUPPORTED_TYPE` 415, `UNREADABLE` 422, `PARSE_FAILED` 422, `PAYLOAD_INVALID` 422, `FETCH_FAILED` 502, plus `NOT_FOUND` 404 / `INTERNAL_ERROR` 500 with safe messages.
- Limits: URL timeout 15s, 5 redirects, 5 MB body, 200,000 extracted characters; PDF 50 MB / 500 pages; DOCX 25 MB; pasted text 1..200,000 chars; 4 concurrent heavy parse jobs per worker.
- URL fetch accepts only `text/html`, `application/xhtml+xml`, `text/plain`; allowed ports `{80,443,8080,8443}`; no embedded credentials; DNS resolved before connect and revalidated at every redirect hop (reject any non-global address, including `169.254.169.254`).
- Sanitizer allowlist: `p,h1,h2,h3,h4,h5,h6,ul,ol,li,blockquote,pre,code,em,strong,b,i,a,img,hr,br,figure,figcaption,table,thead,tbody,tr,th,td,sup,sub`. `a[href,title]` only http/https/mailto, forced `target="_blank" rel="noopener noreferrer nofollow"`; `img[src,alt,title]` only http/https; images dropped for DOCX and when `drop_images=True`. `html`/`body` wrappers stripped before slicing.
- Slicing: `TARGET_SECONDS=600`, `MAX_SECONDS=900`, `HARD_CHUNK_SECONDS=300`, Latin 230 wpm, Urdu 160 wpm; atomic blocks `pre,table,figure,blockquote` never split; heading blocks travel with the following block; deterministic/pure.
- ProcessedDocument contract: `title` 1..300 chars; `source_type` `url|pdf|docx|text`; `language` `en|ur|und`; `direction` `ltr|rtl`; `word_count` and `est_minutes` integers; `slices` items `{idx,html,word_count,est_minutes,start_heading}`.
- No document content in logs; tests must be deterministic (no real network/DNS calls).

## Review Focus

- Mixed public/private DNS answers and redirect hops to loopback, private, link-local, or metadata addresses must fail before any second HTTP request is made.
- Oversized/malformed/encrypted/scanned or mismatched PDF/DOCX/ZIP inputs must return the specified safe error envelope rather than hang, crash, or leak parser tracebacks.
- XSS in malformed HTML, event-handler attributes, `javascript:`/`data:` URLs, SVG/style/iframe/form content, and protocol-relative links must not survive sanitization.
- Oversized paragraphs with inline markup, HTML entities, headings at slice boundaries, and Urdu timing must slice without broken tags/words or orphaned headings.
- Auth, `/health` exemption, Pydantic validation failures, unknown routes, and unhandled exceptions must all preserve the JSON error envelope with no secrets.

---

### Task 1: Engine scaffold, schemas, error envelope, auth, health

**Files:**
- Modify: `apps/engine/requirements.txt`
- Create: `apps/engine/requirements-dev.txt`, `apps/engine/pytest.ini`
- Create: `apps/engine/app/__init__.py`, `apps/engine/app/config.py`, `apps/engine/app/errors.py`, `apps/engine/app/schemas.py`, `apps/engine/app/auth.py`
- Modify: `apps/engine/app/main.py`
- Create: `apps/engine/tests/__init__.py`, `apps/engine/tests/test_health_auth.py`

**Interfaces:**
- Produces: `config` constants (`APP_VERSION = "1.0.0"`, `MAX_CONCURRENT_PARSE_JOBS = 4`, M1 limits); `EngineError(code, message, status_code)`; Pydantic models `ErrorDetail`, `ErrorResponse`, `UrlRequest`, `FileRequest`, `TextRequest`, `Slice`, `ProcessedDocument`; `require_api_key(authorization: str | None = Header(default=None)) -> None`; `create_app() -> FastAPI`; module-level `app`.
- `App` exception handlers translate `EngineError`, `RequestValidationError`, `StarletteHTTPException`, and unexpected exceptions into `ErrorResponse` JSON.

- [ ] **Step 1: Pin requirements and create local venv**

Write the pinned contents above into `requirements.txt` and `requirements-dev.txt` (`-r requirements.txt` plus dev pins), `pytest.ini` with `[pytest]` + `asyncio_mode = auto` + `testpaths = tests`, and create `app/__init__.py`. From `apps/engine`, run `py -m venv venv` then `venv\Scripts\python -m pip install -r requirements-dev.txt`. Expected: install succeeds and `venv\Scripts\python -c "import fastapi, pydantic, nh3, pymupdf, mammoth, trafilatura"` exits 0.

- [ ] **Step 2: Write failing scaffold tests**

`tests/test_health_auth.py` must cover: `GET /health` returns 200 `{"status":"ok","version":"1.0.0"}` without auth; `require_api_key` accepts `Bearer <ENGINE_API_KEY>` when env is set and raises `EngineError("UNAUTHORIZED", ..., 401)` for missing header, wrong token, wrong scheme, and unset/empty env key; a temporary test route raising `EngineError` produces `{"error":{"code":...,"message":...}}` with its status; an unknown route returns 404 JSON envelope with `NOT_FOUND`; an unexpected exception returns 500 JSON envelope `INTERNAL_ERROR` without traceback text. Use `monkeypatch.setenv`/`delenv` and `fastapi.testclient.TestClient`.

- [ ] **Step 3: Run tests to verify they fail**

Run: `venv\Scripts\python -m pytest tests/test_health_auth.py -q`
Expected: FAIL (missing modules/app behavior).

- [ ] **Step 4: Implement scaffold**

`schemas.py`: use Pydantic v2 models. `UrlRequest.url` and `FileRequest.url` are plain `str` (URL validation happens in the fetcher so errors are `INVALID_URL`/`BLOCKED_HOST`); `FileRequest.filename` min length 1 max 255; `TextRequest.text` min length 1 (max enforced by text pipeline so overflow is `TOO_LARGE`), `title: str | None = Field(default=None, max_length=300)`; `ProcessedDocument.title` 1..300; slices as specified. `errors.py`: `EngineError(Exception)` storing `code`, `message`, `status_code`. `auth.py`: read `ENGINE_API_KEY` from `os.environ` at request time; parse `Bearer` scheme case-insensitively; missing/empty expected key or token mismatch raises `EngineError("UNAUTHORIZED", "Authentication required.", 401)`. `main.py`: `create_app()` adds handlers, creates `app.state.parse_semaphore = asyncio.Semaphore(MAX_CONCURRENT_PARSE_JOBS)`, and registers public `GET /health` returning `{"status":"ok","version":APP_VERSION}`; expose module-level `app = create_app()`. Remove legacy root/process-url placeholders. Unexpected exceptions return safe 500 JSON (do not expose exception text).

- [ ] **Step 5: Run scaffold tests**

Run: `venv\Scripts\python -m pytest tests/test_health_auth.py -q`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add apps/engine/requirements.txt apps/engine/requirements-dev.txt apps/engine/pytest.ini apps/engine/app/__init__.py apps/engine/app/config.py apps/engine/app/errors.py apps/engine/app/schemas.py apps/engine/app/auth.py apps/engine/app/main.py apps/engine/tests/test_health_auth.py
git commit -m "feat(engine): add FastAPI scaffold with auth and structured errors"
```

---

### Task 2: Language detection, HTML text helpers, and nh3 sanitizer

**Files:**
- Create: `apps/engine/app/services/language.py`, `apps/engine/app/services/html_text.py`, `apps/engine/app/services/sanitizer.py`
- Create: `apps/engine/tests/test_language.py`, `apps/engine/tests/test_sanitizer.py`
- Create fixture: `apps/engine/tests/fixtures/article.html`

**Interfaces:**
- `detect_language(text: str) -> tuple[Language, Direction]` where `Language = Literal["en","ur","und"]`, `Direction = Literal["ltr","rtl"]`.
- `html_to_text(html: str) -> str` (decoded, whitespace-collapsed visible text); `count_words(text: str) -> int` (whitespace-separated tokens after collapse; empty -> 0).
- `sanitize_html(html: str, *, drop_images: bool = False) -> str`.

- [ ] **Step 1: Write failing utility tests**

`test_language.py`: Latin -> `("en","ltr")`; 20 Arabic-script letters + 80 Latin -> `("ur","rtl")`; 19 Arabic + 81 Latin -> `("en","ltr")`; Arabic-only -> `("ur","rtl")`; digits/punctuation/empty -> `("und","ltr")`. `test_sanitizer.py`: `html_to_text('<p>Hello&nbsp;world &amp; friends</p>') == 'Hello world & friends'` and `count_words` handles entities (`3`); `sanitize_html` strips `script,style,iframe,svg,form,noscript`, event attributes (`onerror`, `onclick`), `javascript:`/`data:`/`vbscript:` URLs, and strips `html`/`body` wrappers; preserves allowed tags (`p,strong,em,blockquote,pre,code,table,thead,tbody,tr,th,td,ul,ol,li,figure,figcaption,sup,sub,hr,br`); keeps `a` http/https/mailto with `href`/`title` and forces `target="_blank"` + `rel="noopener noreferrer nofollow"`; keeps http(s) `img` with `src`/`alt`/`title`; drops `img` entirely when `drop_images=True`; strips unknown attributes/classes; malformed HTML never raises and still removes payloads. `tests/fixtures/article.html` is a realistic article page with `<title>`, `<article>` heading/paragraphs, nav/footer boilerplate, relative link/image, and `<script>` for later URL tests.

- [ ] **Step 2: Run tests to verify they fail**

Run: `venv\Scripts\python -m pytest tests/test_language.py tests/test_sanitizer.py -q`
Expected: FAIL (modules missing).

- [ ] **Step 3: Implement utilities**

Language counts Arabic-script letters in `\u0600-\u06FF`, `\u0750-\u077F`, `\uFB50-\uFDFF`, `\uFE70-\uFEFF` vs `[A-Za-z]`; denominator is all letters only; Arabic ≥ 20% -> `ur/rtl`, else Latin > 0 -> `en/ltr`, else `und/ltr`. Sanitizer uses `nh3.clean` with the exact allowlist, allowed URL schemes `http,https,mailto`, `link_rel="noopener noreferrer nofollow"`, strips comments, then post-processes with BeautifulSoup to enforce `a` target/rel, drop non-http(s) `img`, and drop all images when requested; parse output with `html.parser` so wrappers do not survive. `html_text.py` uses BeautifulSoup (`html.parser`) and strips whitespace-only nodes before joining/collapsing.

- [ ] **Step 4: Run utility tests**

Run: `venv\Scripts\python -m pytest tests/test_language.py tests/test_sanitizer.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/engine/app/services/language.py apps/engine/app/services/html_text.py apps/engine/app/services/sanitizer.py apps/engine/tests/test_language.py apps/engine/tests/test_sanitizer.py apps/engine/tests/fixtures/article.html
git commit -m "feat(engine): add language detection and HTML sanitizer"
```

---

### Task 3: Deterministic reading slicer

**Files:**
- Create: `apps/engine/app/services/slicer.py`
- Create: `apps/engine/tests/test_slicer.py`

**Interfaces:**
- Constants in module: `TARGET_SECONDS = 600`, `MAX_SECONDS = 900`, `HARD_CHUNK_SECONDS = 300`, `WPM_LATIN = 230`, `WPM_URDU = 160`.
- `slice_html(html: str, language: Language) -> list[Slice]` consuming `Slice` from `app.schemas`; input is sanitized HTML; output slices have sequential `idx`, `html`, `word_count`, `est_minutes=max(1, round(seconds/60))`, and `start_heading` (nearest preceding heading text, including a heading that starts the slice, else `None`).

- [ ] **Step 1: Write failing slicer tests**

Cover: (a) short document total ≤600s returns one slice with `idx=0`; (b) 30-minute multi-paragraph doc (e.g. 6900 Latin words across paragraphs) returns multiple slices, every non-atomic block duration fits target/max rules, total slice word counts equal input words, and `sum(slice.est_minutes)` is the document estimate; (c) Latin two-paragraph total 2000 words -> 1 slice, same text as `ur` -> 2 slices (160 wpm) with `rtl` timing; (d) giant normal paragraph >900s splits at sentence boundaries into multiple same-tag `<p>` chunks each around 300s, preserving all words/punctuation and never breaking a tag or inline element like `<em>`; (e) giant `<pre>` >900s stays whole in its own slice between short paragraphs; single `<table>` >900s also stays whole; (f) heading at boundary: when current slice ≥420s and next block is a heading, close before the heading (heading starts next slice); when heading + following paragraph would exceed 600s, close before heading so heading and following paragraph stay together; corpus with entities (`&nbsp;`, `&amp;`) counts words after decoding; `start_heading` correct across slices; document ending with a trailing heading does not crash.

- [ ] **Step 2: Run tests to verify they fail**

Run: `venv\Scripts\python -m pytest tests/test_slicer.py -q`
Expected: FAIL (module missing).

- [ ] **Step 3: Implement slicer**

Parse sanitized HTML with BeautifulSoup, take top-level block elements in order (unwrap `html`/`body`), compute text/words via `html_to_text`/`count_words`; tag sets: atomic `{pre,table,figure,blockquote}`, heading `{h1..h6}`, normal `{p,ul,ol}` plus other blocks. Convert words to seconds with `wpm = 160 if language=="ur" else 230`. Pre-split normal blocks > `MAX_SECONDS` at sentence boundaries (`[.!?۔؟]+` plus trailing quotes/brackets) into greedy chunks near `HARD_CHUNK_SECONDS`, only cutting between top-level text/inline nodes so inline tags stay intact; if a block has no safe boundary, leave it unsplit. Group headings with their following non-heading block; never end a slice on a heading; if current slice has content and (next is heading with current ≥420s, or adding next group would exceed `TARGET_SECONDS`/`MAX_SECONDS`), close before the heading/group; oversized atomic blocks become their own slice. `start_heading` is last heading seen before or at the slice start; `est_minutes` per spec. Return `list[Slice]`.

- [ ] **Step 4: Run slicer tests**

Run: `venv\Scripts\python -m pytest tests/test_slicer.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/engine/app/services/slicer.py apps/engine/tests/test_slicer.py
git commit -m "feat(engine): add deterministic reading slicer"
```

---

### Task 4: Document assembly, text pipeline, and `/process/text`

**Files:**
- Create: `apps/engine/app/services/parser/__init__.py`, `apps/engine/app/services/parser/text_parser.py`, `apps/engine/app/services/document.py`, `apps/engine/app/api/routes.py`
- Modify: `apps/engine/app/main.py`
- Create: `apps/engine/tests/test_text_pipeline.py`, `apps/engine/tests/test_text_route.py`

**Interfaces:**
- `ParsedContent` dataclass: `title: str`, `blocks_html: str`, `author: str | None = None`, `site_name: str | None = None`.
- `assemble_document(content: ParsedContent, *, source_type: SourceType, source_url: str | None = None, drop_images: bool = False) -> ProcessedDocument`: sanitize blocks, reject empty visible text with `UNREADABLE`, detect language from sanitized visible text, slice, and set `word_count`/`est_minutes` as sums over slices.
- `process_text(text: str, title: str | None = None) -> ProcessedDocument`.
- `app.api.routes.router = APIRouter(prefix="/process", dependencies=[Depends(require_api_key)])` with `POST /text`; `main.py` includes router.

- [ ] **Step 1: Write failing tests**

`test_text_pipeline.py`: normalizes CRLF; blank-line paragraphs become escaped `<p>` (no raw `<script>`/`&` injection); provided title used and not removed from body; without title, a first non-empty line ≤120 chars becomes title and is removed from body; a longer first line yields a ≤120-char title without dropping body; whitespace-only -> `UNREADABLE`; `len(normalized) > 200_000` -> `TOO_LARGE`; appended Urdu text -> `language="ur"`, `direction="rtl"`; response has `source_type="text"`, `source_url=None`, non-empty slices, words/minutes. `test_text_route.py`: `/process/text` without/with wrong bearer -> 401 envelope; invalid body (`{}`, wrong types) -> 422 envelope code `PAYLOAD_INVALID`; valid request -> 200 `ProcessedDocument`; engine error -> mapped status/envelope; unknown route -> 404 envelope.

- [ ] **Step 2: Run tests to verify they fail**

Run: `venv\Scripts\python -m pytest tests/test_text_pipeline.py tests/test_text_route.py -q`
Expected: FAIL.

- [ ] **Step 3: Implement assembly and text route**

`text_parser.py` normalizes `\r\n`/`\r` to `\n`; if >200,000 chars raises `TOO_LARGE`; splits on blank lines (`\n\s*\n`), collapses whitespace inside each paragraph, escapes with `html.escape(..., quote=False)`, wraps in `<p>`; if no paragraphs -> `UNREADABLE`. Title logic as specified; default title fallback `"Untitled"` only if no usable text title (but nonempty body). `assemble_document` trims title, falls back `"Untitled"`, truncates to 300; sanitizes with `sanitize_html(..., drop_images=...)`; calls `detect_language` and `slice_html`; sum slice word counts/minutes. Router response model `ProcessedDocument`; FastAPI validation errors handled globally. Do not log document content.

- [ ] **Step 4: Run tests**

Run: `venv\Scripts\python -m pytest tests/test_text_pipeline.py tests/test_text_route.py tests/test_health_auth.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/engine/app/services/parser/__init__.py apps/engine/app/services/parser/text_parser.py apps/engine/app/services/document.py apps/engine/app/api/routes.py apps/engine/app/main.py apps/engine/tests/test_text_pipeline.py apps/engine/tests/test_text_route.py
git commit -m "feat(engine): add document assembly and text processing route"
```

---

### Task 5: SSRF-safe fetcher with redirect and size controls

**Files:**
- Create: `apps/engine/app/services/fetcher.py`
- Create: `apps/engine/tests/test_fetcher.py`

**Interfaces:**
- `FetchResult` frozen dataclass: `url: str` (final URL after redirects), `content: bytes`, `content_type: str`, `charset: str | None`.
- `validate_url(url: str) -> str` (returns hostname; raises `INVALID_URL`).
- `resolve_host(hostname: str, port: int) -> list[str]` (sync, patchable in tests).
- `validate_public_addresses(addresses: list[str]) -> None` (raises `BLOCKED_HOST` on any non-global/empty).
- `async def safe_fetch(url: str, *, allowed_content_types: set[str], max_bytes: int, timeout: float = 15.0, max_redirects: int = 5) -> FetchResult`.
- `decode_text(result: FetchResult) -> str` (charset header -> UTF-8 fallback, replacement on decode errors).

- [ ] **Step 1: Write failing fetcher tests**

Use `respx` + monkeypatch `resolve_host` (no real DNS). Cover: `validate_url` rejects ftp/file/javascript/data schemes, missing host, embedded credentials, ports outside `{80,443,8080,8443}`, malformed ports; accepts http/https, default ports, 8080/8443, IPv6 host. `validate_public_addresses` table: `127.0.0.1`, `10.0.0.1`, `172.16.0.1`, `192.168.1.1`, `169.254.169.254`, `0.0.0.0`, `::1`, `fc00::1`, `fe80::1`, mixed `["93.184.216.34","127.0.0.1"]` -> `BLOCKED_HOST`; public IPv4/IPv6 pass; empty list -> `BLOCKED_HOST`; DNS `socket.gaierror` -> `FETCH_FAILED`. Fetch tests: success with charset latin-1 and unknown charset fallback; relative/absolute redirects resolve and return final URL; redirect from a public host to metadata IP (`Location: http://169.254.169.254/...`) raises `BLOCKED_HOST` and the metadata URL is never requested; 6 redirects -> `FETCH_FAILED`; 5 redirects then 200 succeeds; disallowed content-type -> `UNSUPPORTED_TYPE`; non-2xx -> `FETCH_FAILED`; `content-length` > max and chunked stream > max -> `TOO_LARGE` (no content length); timeout/`httpx` error -> `FETCH_FAILED`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `venv\Scripts\python -m pytest tests/test_fetcher.py -q`
Expected: FAIL.

- [ ] **Step 3: Implement fetcher**

Parse with `urllib.parse.urlsplit`; validate scheme/host/credentials/port. `resolve_host` uses `socket.getaddrinfo(hostname, port, type=SOCK_STREAM)` and returns unique addresses; run via `asyncio.to_thread`. Reject if any `ipaddress.ip_address(addr).is_global` is false (also explicit metadata IP reject). `safe_fetch` loops manually `httpx.AsyncClient(follow_redirects=False, timeout=timeout)`: validate URL and public DNS each hop before `client.stream("GET", current_url)`; if status in redirect codes (301,302,303,307,308), read `Location`, fail `FETCH_FAILED` if missing or hops exhausted, resolve relative with `urljoin`, continue; otherwise check 2xx, media type base (split `;` lower) in allowed set else `UNSUPPORTED_TYPE`, check `Content-Length`, stream chunks and enforce `max_bytes`, parse charset parameter, return `FetchResult`. Catch `httpx.HTTPError`/timeouts as `FETCH_FAILED`. Never log body/content.

- [ ] **Step 4: Run fetcher tests**

Run: `venv\Scripts\python -m pytest tests/test_fetcher.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/engine/app/services/fetcher.py apps/engine/tests/test_fetcher.py
git commit -m "feat(engine): add SSRF-safe fetcher with redirect controls"
```

---

### Task 6: URL extraction pipeline and `/process/url`

**Files:**
- Modify: `apps/engine/app/services/scraper/url_scraper.py` (replace legacy extraction)
- Modify: `apps/engine/app/api/routes.py`
- Create: `apps/engine/tests/test_url_pipeline.py`

**Interfaces:**
- `async def process_url(url: str) -> ProcessedDocument` using `safe_fetch(..., allowed_content_types={"text/html","application/xhtml+xml","text/plain"}, max_bytes=5MB, timeout=15.0, max_redirects=5)`, trafilatura extraction, metadata, URL resolution, sanitizer, language, slicer.
- Route `POST /process/url` with `UrlRequest`, response `ProcessedDocument`.

- [ ] **Step 1: Write failing URL tests**

Monkeypatch `resolve_host` and use `respx` to serve fixtures/inline HTML. Cover: realistic `tests/fixtures/article.html` extracts main article (title, paragraphs, not nav/footer), resolves relative `href`/`src` to absolute, keeps link `target="_blank"`/forced `rel`, drops non-http(s) image, strips script/event payloads, sets `source_type="url"`, `source_url` to final URL after redirect, non-empty slices/word count; trafilatura failure (`monkeypatch` extract -> `None`) triggers BeautifulSoup fallback using `main`/`article`/`body` and removes `script,style,nav,header,footer,aside,form,iframe,noscript,svg`, removes figures lacking both image and figcaption while keeping `<figure><img><figcaption>`; file with no figcaption removed; metadata title precedence trafilatura -> `<title>` -> hostname and truncated to 300; author/site_name when present else `None`; `text/plain` response becomes escaped paragraphs with hostname title; Urdu HTML -> `ur/rtl`; visible text >200k -> `TOO_LARGE`; empty extraction -> `UNREADABLE`; route auth/validation (invalid URL -> `INVALID_URL` 400, blocked host -> 400 envelope).

- [ ] **Step 2: Run tests to verify they fail**

Run: `venv\Scripts\python -m pytest tests/test_url_pipeline.py -q`
Expected: FAIL.

- [ ] **Step 3: Implement URL pipeline**

Replace `url_scraper.py`: call `safe_fetch`; `decode_text`; if `text/plain`, wrap escaped blank-line paragraphs and title from hostname (or `<title>` unavailable); for HTML use `trafilatura.extract(html, output_format="html", favor_precision=True, include_links=True, include_images=True, include_tables=True)` and `trafilatura.extract_metadata(html, default_url=final_url)` for title/author/sitename; if extraction is empty/None use BeautifulSoup fallback (choose `main` -> `article` -> `body`, remove boilerplate tags except keep `figure` only when it contains both `img` and `figcaption`, serialize contents). Resolve all `a[href]`/`img[src]` with `urljoin(final_url, value)`; drop `img` whose resolved scheme is not http/https; drop empty `a[href]`; visible text length >200_000 after extraction -> `TOO_LARGE`; empty -> `UNREADABLE`. Title precedence/metadata fallback; build `ParsedContent` and `assemble_document(..., source_type="url", source_url=final_url)`. Add route.

- [ ] **Step 4: Run URL tests and existing tests**

Run: `venv\Scripts\python -m pytest tests/test_url_pipeline.py tests/test_fetcher.py tests/test_text_route.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/engine/app/services/scraper/url_scraper.py apps/engine/app/api/routes.py apps/engine/tests/test_url_pipeline.py
git commit -m "feat(engine): add URL extraction and processing route"
```

---

### Task 7: PDF pipeline

**Files:**
- Create: `apps/engine/app/services/parser/pdf_parser.py`
- Create: `apps/engine/tests/fixtures/build_fixtures.py`, `apps/engine/tests/fixtures/sample.pdf`, `apps/engine/tests/fixtures/scanned.pdf`
- Create: `apps/engine/tests/test_pdf_pipeline.py`

**Interfaces:**
- `process_pdf(data: bytes, filename: str) -> ProcessedDocument`.
- Fixtures: `sample.pdf` (metadata title `PDF Fixture Title`, author `Fixture Author`; >200 non-whitespace chars; headings at font ratios ≥1.6, ≥1.35, ≥1.2; paragraphs; bullet line; page numbers) and `scanned.pdf` (image/no-text page). `build_fixtures.py` regenerates both with PyMuPDF and is committed.

- [ ] **Step 1: Write failing PDF tests**

Use fixtures. Cover: `sample.pdf` -> `source_type="pdf"`, title from PDF metadata, author from metadata, `language="en"`, `direction="ltr"`, slices non-empty, word count matches extracted words, heading tags present at expected levels, bullet item becomes `<li>`, page-number lines not emitted, `source_url=None`; size over `MAX_PDF_BYTES` (monkeypatch limit to fixture size - 1) -> `TOO_LARGE`; pages over `MAX_PDF_PAGES` (monkeypatch limit to 1 using a 2-page fixture or generated doc) -> `TOO_LARGE`; password-protected PDF -> `UNREADABLE`; owner-password/empty-user-password encrypted PDF opens and processes; `scanned.pdf` -> `UNREADABLE` with exact message `"This PDF looks like a scan. Try a text-based PDF."`; malformed `%PDF-` bytes -> `PARSE_FAILED`; missing metadata title falls back to filename stem and truncates/title within 300.

- [ ] **Step 2: Run tests to verify they fail**

Run: `venv\Scripts\python -m pytest tests/test_pdf_pipeline.py -q`
Expected: FAIL.

- [ ] **Step 3: Implement PDF parser and fixtures**

`build_fixtures.py` creates PDFs with PyMuPDF (`fitz`) in `tests/fixtures/`; run it with venv python and commit binaries. Parser: read `MAX_PDF_BYTES`/`MAX_PDF_PAGES` from module constants imported from config; reject `len(data) > MAX_PDF_BYTES` first (`TOO_LARGE`); open via `fitz.open(stream=data, filetype="pdf")` catching parse errors -> `PARSE_FAILED`; if `needs_pass`, try `authenticate("")`, if still locked -> `UNREADABLE`; page count >`MAX_PDF_PAGES` -> `TOO_LARGE`; iterate pages using `page.get_text("dict")`, collect lines/spans with text, size, y positions; determine body font size (weighted mode/median of text length across document); ratio thresholds: ≥1.6 -> h1, ≥1.35 -> h2, ≥1.2 -> h3 (max h3), else p; group adjacent lines into paragraphs by vertical gap (> ~1.5× line height) and font-size class changes; detect bullet-prefixed lines (`^[•▪◦\-*]\s+`) as `<li>` grouped into `<ul>`; skip standalone page-number lines matching `^(?:page\s+)?\d{1,4}$` (case-insensitive); HTML-escape text, join line texts with spaces; if total extracted non-whitespace chars <200 -> `UNREADABLE` exact scan message. Title metadata or filename stem (trimmed ≤300), author metadata optional. Assemble via `assemble_document` with `source_type="pdf"`.

- [ ] **Step 4: Run PDF tests**

Run: `venv\Scripts\python -m pytest tests/test_pdf_pipeline.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/engine/app/services/parser/pdf_parser.py apps/engine/tests/fixtures/build_fixtures.py apps/engine/tests/fixtures/sample.pdf apps/engine/tests/fixtures/scanned.pdf apps/engine/tests/test_pdf_pipeline.py
git commit -m "feat(engine): add PDF text extraction pipeline"
```

---

### Task 8: DOCX pipeline and `/process/file` with sniffing

**Files:**
- Create: `apps/engine/app/services/parser/docx_parser.py`, `apps/engine/app/services/file_processor.py`
- Modify: `apps/engine/tests/fixtures/build_fixtures.py` (add `sample.docx` generation), create `apps/engine/tests/fixtures/sample.docx`
- Modify: `apps/engine/app/api/routes.py`
- Create: `apps/engine/tests/test_docx_pipeline.py`, `apps/engine/tests/test_file_route.py`

**Interfaces:**
- `process_docx(data: bytes, filename: str) -> ProcessedDocument`.
- `async def process_file(url: str, filename: str) -> ProcessedDocument`.
- Route `POST /process/file` with `FileRequest`, response `ProcessedDocument`.

- [ ] **Step 1: Write failing DOCX/file tests**

`test_docx_pipeline.py`: use stored `sample.docx` (core title `DOCX Fixture Title`, Heading 1/2, paragraphs with bold/italic, bullet and numbered list, 2x2 table, embedded image); assert title, `source_type="docx"`, headings map to `h1`/`h2` (heading 5/6 capped at `h4` if tested), list/table preserved, no `<img>`/data URI in output, slices/words present; missing core title falls back to filename stem; `.docm` filename or macro-enabled content -> `UNSUPPORTED_TYPE`; malformed zip/docx -> `PARSE_FAILED`; empty docx -> `UNREADABLE`. `test_file_route.py` (respx + monkeypatch `resolve_host`): valid PDF and DOCX signed URLs return correct source types; extension `.txt`/`.docm` -> `UNSUPPORTED_TYPE` before fetch; `.pdf` URL serving `%PDF-` bytes with filename `.pdf` succeeds; extension/content magic mismatch (DOCX bytes named `.pdf` and PDF bytes named `.docx`) -> `UNSUPPORTED_TYPE`; file fetch content type html/not allowed -> `UNSUPPORTED_TYPE`; over byte cap (monkeypatch limit or oversized) -> `TOO_LARGE`; auth required; invalid body -> `PAYLOAD_INVALID` envelope; redirect to private host -> `BLOCKED_HOST`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `venv\Scripts\python -m pytest tests/test_docx_pipeline.py tests/test_file_route.py -q`
Expected: FAIL.

- [ ] **Step 3: Implement DOCX and file dispatcher**

Fixture builder uses `docx.Document` (dev dependency), sets core title, headings, paragraphs, table, bullet/numbered lists, and a tiny embedded PNG, saves `sample.docx`. `docx_parser.py`: reject extension `.docm`; reject `len(data) > MAX_DOCX_BYTES`; validate zip with `zipfile.ZipFile(io.BytesIO(data))` requiring `[Content_Types].xml` and `word/document.xml`, reject macro-enabled content types (`macroEnabled`) -> `UNSUPPORTED_TYPE`; parse core title from `docProps/core.xml` `<dc:title>` if present; convert with `mammoth.convert_to_html(io.BytesIO(data), convert_image=lambda image: [], style_map=...)` mapping Heading 1..4 to h1..h4 (headings 5/6 capped to h4); catch parser/zip errors -> `PARSE_FAILED`; drop images again via `assemble_document(..., drop_images=True)`; title = core title or `Path(filename).stem`, trim 300; author optional from core props `dc:creator`. `file_processor.py`: extension lower in `.pdf`, `.docx` (reject `.docm` explicitly) else `UNSUPPORTED_TYPE`; choose byte cap (50MB PDF / 25MB DOCX) and allowed content types (`application/pdf`, `application/vnd.openxmlformats-officedocument.wordprocessingml.document`, `application/octet-stream`); call `safe_fetch` with 30s timeout, 5 redirects; sniff bytes: PDF must start `%PDF-`; DOCX must be zip with `[Content_Types].xml` + `word/document.xml` and no macro-enabled marker; mismatch -> `UNSUPPORTED_TYPE`; dispatch to `process_pdf`/`process_docx`. Add `/process/file` route. `safe_fetch`/auth errors propagate as envelopes.

- [ ] **Step 4: Run tests**

Run: `venv\Scripts\python -m pytest tests/test_docx_pipeline.py tests/test_file_route.py tests/test_pdf_pipeline.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/engine/app/services/parser/docx_parser.py apps/engine/app/services/file_processor.py apps/engine/app/api/routes.py apps/engine/tests/fixtures/build_fixtures.py apps/engine/tests/fixtures/sample.docx apps/engine/tests/test_docx_pipeline.py apps/engine/tests/test_file_route.py
git commit -m "feat(engine): add DOCX pipeline and file processing route"
```

---

### Task 9: Concurrency gate, container, env docs, and full verification

**Files:**
- Modify: `apps/engine/app/main.py`, `apps/engine/app/api/routes.py`
- Create: `apps/engine/app/dependencies.py` (or place in main), `apps/engine/Dockerfile`, `apps/engine/.dockerignore`, `apps/engine/.env.example`
- Modify: `.env.example` (engine section add `ENGINE_API_KEY`)
- Create: `apps/engine/tests/test_ops.py`

**Interfaces:**
- `acquire_parse_slot(request: Request)` async generator dependency acquires `request.app.state.parse_semaphore`; `parse_semaphore` initialized with `asyncio.Semaphore(MAX_CONCURRENT_PARSE_JOBS)` (4); `/process/*` router depends on auth and parse slot; `/health` remains unguarded.
- Docker image runs as non-root, Python 3.12-slim, installs requirements, exposes 8000, healthchecks `/health`, runs uvicorn `app.main:app`.

- [ ] **Step 1: Write failing ops tests**

`test_ops.py`: direct async test enters `acquire_parse_slot` across 6 concurrent tasks with a fake request carrying `Semaphore(4)` and tracks max active; assert max active == 4 and all complete; assert `create_app().state.parse_semaphore` starts at 4. Static Dockerfile assertions: `FROM python:3.12-slim`, non-root `USER`, `HEALTHCHECK`, `EXPOSE 8000`, `uvicorn app.main:app`, `ENGINE_PORT`; `.dockerignore` excludes tests/venv/pycache. Also test protected process routes return 401 without key while `/health` returns 200.

- [ ] **Step 2: Run tests to verify they fail**

Run: `venv\Scripts\python -m pytest tests/test_ops.py -q`
Expected: FAIL.

- [ ] **Step 3: Implement ops configuration**

Add dependency in `app/dependencies.py`: `async def acquire_parse_slot(request: Request): async with request.app.state.parse_semaphore: yield`. Router dependencies `[Depends(require_api_key), Depends(acquire_parse_slot)]` (auth first so unauthenticated calls do not consume slots). `create_app` sets state semaphore. Dockerfile as above with `RUN addgroup --system kradle && adduser --system --ingroup kradle kradle` (or Debian `adduser` compatible), copy `requirements.txt`, `pip install --no-cache-dir -r requirements.txt`, copy `app`, `USER kradle`, `HEALTHCHECK` using Python `urllib.request.urlopen('http://127.0.0.1:8000/health')`, `CMD ["sh","-c","uvicorn app.main:app --host 0.0.0.0 --port ${ENGINE_PORT:-8000}"]`. `.dockerignore`: `venv`, `.venv`, `__pycache__`, `*.pyc`, `.pytest_cache`, `tests`. `apps/engine/.env.example` with `ENGINE_API_KEY=replace-with-32-byte-random-secret` and `ENGINE_PORT=8000`; add same key placeholder to root `.env.example` Engine section.

- [ ] **Step 4: Run full automated gate**

Run from `apps/engine`:
```bash
venv\Scripts\python -m pytest -q
```
Expected: all tests pass. Also run `venv\Scripts\python -m compileall -q app`.

- [ ] **Step 5: Live smoke check via `/docs`**

Start `venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000` with `ENGINE_API_KEY=smoke-test-key` in the process env; verify `GET /health` returns exact JSON, `GET /docs` returns 200 HTML, `GET /openapi.json` includes `/health`, `/process/url`, `/process/file`, `/process/text`; POST `/process/text` without auth -> 401 envelope; with bearer key and `{"text":"Hello world. This is a test."}` -> 200 `ProcessedDocument`. Stop the server afterward. If step 4/5 requires edits, commit them as `fix(engine): ...`.

- [ ] **Step 6: Commit**

```bash
git add apps/engine/app/main.py apps/engine/app/api/routes.py apps/engine/app/dependencies.py apps/engine/Dockerfile apps/engine/.dockerignore apps/engine/.env.example .env.example apps/engine/tests/test_ops.py
git commit -m "chore(engine): add parse concurrency gate and container config"
```

---

## Definition of Done

- `GET /health` returns `{"status":"ok","version":"1.0.0"}` without auth; every other route requires bearer auth.
- Text, URL, PDF, and DOCX pipelines return valid `ProcessedDocument` JSON with sanitized HTML and deterministic slices.
- SSRF/XSS corpora, size/page/char limits, error envelopes, slicing edge cases, and route auth have passing pytest coverage.
- PDF scan returns exact `UNREADABLE` guidance; DOCX/PDF magic sniffing rejects mismatches.
- Dockerfile and `.env.example` are committed; full pytest suite, compile check, and live `/docs` smoke check pass.

