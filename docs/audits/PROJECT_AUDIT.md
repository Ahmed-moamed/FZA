# PROJECT AUDIT & HOSTING AUDIT — Future Zone Academy (FZA)

**Audit Date:** 2026-12-02  
**Project Root:** `d:\FZA content`  
**Stack:** Static HTML5 / CSS3 / Vanilla JS (ES2020+) + Firebase Compat SDK v10.8.0 (Firestore) + Optional Local Python Bottle/SQLite (`server.py`)

---

## 1. Folder Structure & Inventory

- **Public Website:** `index.html`, `404.html`, `assets/logo.png`, `courses/*.pdf`
- **Admin Dashboard:** `admin.html`
- **Firebase Config & Rules:** `firebase-config.js`, `firebase.json`, `.firebaserc`, `firestore.rules`, `firestore.indexes.json`
- **Local Dev Backend (Optional):** `server.py`, `backend/database.py`, `fza.db`, `run_fza.bat`, `test_server.py`
- **Deployment Helper:** `deploy_firebase.bat`, `FIREBASE_GUIDE.md`

---

## 2. Critical & High Findings (Pre-Remediation)

| ID | Severity | Area | Finding | Location | Recommended Fix |
|---|---|---|---|---|---|
| AUD-01 | **CRITICAL** | Security / Firestore | `firestore.rules` allows `read, write: if true` on almost all collections (`courses`, `settings`, `enrollments`, `audit_log`). Any unauthenticated user can overwrite or delete all data. | `firestore.rules` | Enforce Firebase Auth (`request.auth != null`) for all admin writes and private reads (`enrollments`, `audit_log`); restrict public `settings` and `courses` to read-only. |
| AUD-02 | **CRITICAL** | Auth / Secrets | Admin credentials (`admin_email`, `admin_password`) are stored in `settings` and checked client-side if Firebase is used without Firebase Auth. `GET /api/settings` also returns all `settings` keys. | `server.py`, `admin.html`, `index.html` | Strip `admin_password` from `GET /api/settings`; integrate Firebase Authentication (`firebase-auth-compat.js`) with in-memory persistence (`Persistence.NONE`) for production Firebase mode. |
| AUD-03 | **HIGH** | No-Persistent-Local-Data | `admin.html` and `index.html` use `localStorage['fza-admin-v1']`, `localStorage['fza_admin_handoff']`, and `sessionStorage` to persist business data and auth state across reloads. | `admin.html`, `index.html` | Remove all `localStorage` and `sessionStorage` persistence for business data and auth; use memory-only state + Firestore `onSnapshot` (with Firestore persistence disabled). |
| AUD-04 | **HIGH** | Firebase Single Source of Truth | `firebase-config.js` has placeholder keys; `index.html` falls back silently to hardcoded mock arrays (`C`, `O`, `FQ`) when Firebase is unavailable. | `firebase-config.js`, `index.html` | Keep Firebase as authoritative source when configured; show transparent loading/empty/error states instead of silently serving stale local data when disconnected. |
| AUD-05 | **HIGH** | Hosting & Security Headers | Missing `robots.txt`, `sitemap.xml`, `site.webmanifest`, `vercel.json`, `.env.example`, `.gitignore`, and HTTP security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control: no-store` on `/admin` and `/api/**`). | Project Root, `firebase.json` | Add `robots.txt`, `sitemap.xml`, `site.webmanifest`, `vercel.json`, `.env.example`, `.gitignore`, and configure security/cache headers in `firebase.json` & `vercel.json`. |
| AUD-06 | **MEDIUM** | Technical SEO | `index.html` lacks `<link rel="canonical">`, Open Graph (`og:*`), Twitter Card tags, and Schema.org JSON-LD (`EducationalOrganization`, `WebSite`). `admin.html` lacks `noindex, nofollow`. | `index.html`, `admin.html` | Add canonical, OG/Twitter tags, and factual JSON-LD to `index.html`; add `<meta name="robots" content="noindex, nofollow">` to `admin.html`. |
| AUD-07 | **MEDIUM** | Architecture / Rendering | Course detail views use client-side hash routing (`#c-<slug>`), so search engine crawlers cannot index individual course URLs without JS execution. | `index.html` | Document CSR hash-routing limitation in `SEO_AUDIT.md`; include published course summary metadata in structured data where factual. |
| AUD-08 | **LOW** | Listener Lifecycle | `onSnapshot` listeners in `index.html` and `admin.html` are attached without storing unsubscribe handles for cleanup on logout/teardown. | `index.html`, `admin.html` | Store `unsub` callbacks in an array and clean them up on logout / re-init to prevent duplicate listeners. |

---

## 3. Feature Inventory Classification

| Feature | Role | Status | Notes |
|---|---|---|---|
| 5-Academy Showcase & Parallax Hero | Public | **Fully Implemented** | Coding, Boxing, English, Quran, Nursery |
| Course Catalog, Search & Filter | Public | **Fully Implemented** | Live filter + search + detail view (`#c-<id>`) |
| Course Curriculum & Package Pricing | Public | **Fully Implemented** | Dynamic 1/2/3+ pax pricing |
| Enrollment Form + WhatsApp Integration | Public | **Fully Implemented** | Validates Egyptian phone, writes to Firestore/API, opens `wa.me` |
| Hidden Footer Admin Entry & Login | Admin | **Implemented (Needs Firebase Auth hardening)** | Currently uses custom email/pass; upgrading to support Firebase Auth in-memory |
| Admin CRUD (Courses, Groups, Offers, Programs, Instructors, Media) | Admin | **Fully Implemented** | Connected to Firestore & SQLite API |
| Enrollment Management & CSV Export | Admin | **Fully Implemented** | Status updates, WhatsApp/Call links, UTF-8 BOM CSV |
| Settings & Announcement Banner | Admin | **Fully Implemented** | Real-time propagation |
| Real-time Sync (`onSnapshot`) | Both | **Implemented (Needs `firebase-config.js` keys)** | Verified syntax & structure; live cloud test requires real Firebase project keys |
