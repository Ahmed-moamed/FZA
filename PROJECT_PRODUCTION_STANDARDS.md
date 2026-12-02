# PROJECT PRODUCTION STANDARDS — Future Zone Academy (FZA)

## 1. Architecture
- **Frontend:** Vanilla HTML5/CSS3/JS (`index.html` for public visitors, `admin.html` for administrators, `404.html` for not-found).
- **Backend (Production):** Google Firebase (Cloud Firestore + Firebase Authentication + Firebase Hosting).
- **Backend (Local Dev):** Python Bottle + SQLite (`server.py`, `backend/database.py`) for offline/local development only.

## 2. Firebase as Single Source of Truth & No-Persistent-Local-Data Policy
- **Prohibited:** `localStorage`, `sessionStorage`, `IndexedDB`, and Firestore offline persistence (`persistence: false`) MUST NOT be used to persist dynamic business data or authentication sessions across reloads.
- **Allowed:** In-memory JavaScript state only. Reloading the admin dashboard requires re-authentication (in-memory auth persistence `firebase.auth.Auth.Persistence.NONE`).
- **Listener Management:** Every `onSnapshot()` subscription must be registered in a cleanup list and unsubscribed before re-attaching or on logout.

## 3. Security Standards
- `firestore.rules` must deny all unauthenticated writes to `courses`, `programs`, `groups`, `offers`, `instructors`, `settings`, and `audit_log`.
- `GET /api/settings` must never return `admin_password` or sensitive credentials.
- All user-supplied strings rendered into HTML must be escaped (`esc()`).
- Security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Cache-Control: no-store` on dynamic APIs and `/admin`) must be enforced in `firebase.json` and `vercel.json`.

## 4. Technical SEO & Hosting Standards
- `index.html` must include canonical URL, Open Graph tags, Twitter tags, and factual `EducationalOrganization` + `WebSite` JSON-LD (no fabricated reviews, ratings, or addresses).
- `admin.html` must include `<meta name="robots" content="noindex, nofollow">`.
- `robots.txt` must allow public pages and disallow `/admin`, `/admin.html`, `/dashboard`, `/api/`.
- `sitemap.xml` must list only public indexable URLs.
