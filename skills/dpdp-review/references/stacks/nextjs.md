# Next.js

## Where authentication lives
- **Route handlers** (`app/**/route.ts`): each exported `GET`, `POST`, ... is a public endpoint.
  Auth is whatever the handler calls (`auth()`, `getServerSession`, a cookie check).
- **Server Actions** (`"use server"`): every exported async function in such a file, and every
  inline action, is a public POST endpoint callable without the form that uses it. Each must
  check the session and the record's owner itself (C2).
- **middleware.ts / proxy.ts** (renamed `proxy` in Next.js 16): runs only for paths its
  `matcher` covers. A matcher that excludes `/api` or one route group leaves those open. Read
  the matcher before counting a route as protected.
- **Pages Router** (`pages/api/**`): `export default` handler per file.
- Server Components fetch data on the server: check what they read for the signed-in user, not
  only what the page shows.

## Where personal data hides
- `NEXT_PUBLIC_*` variables are shipped to every browser: never keys or internal URLs (C1).
- Client state persisted to `localStorage` (zustand `persist`, redux-persist) (C8).
- `fetch` caches and `unstable_cache` / `"use cache"` results keyed by user data; ISR pages
  built with personal data are served to everyone (C2, E3).
- Fonts: `next/font/google` downloads the font at build time (no request from the browser),
  while a CSS `@import` of fonts.googleapis.com sends each visitor's IP address to Google (G1).
- Analytics and tag-manager scripts in `app/layout.tsx` load on every page (J1).

## What the scanner sees, and misses
- Sees: route handlers, Pages API routes, Server Actions, middleware or proxy with its matcher,
  CSP in `next.config.*`, middleware or a single response, web storage writes, external scripts.
- Misses: auth enforced in a shared layout or wrapper the handler imports under another name;
  matcher logic in code (`if (pathname.startsWith(...))`); data exposed through Server
  Components props. Read the middleware or proxy and one Server Component per area.

## Fix shapes
- One `requireUser()` / `requireRole()` helper called first in every handler and action, with a
  test that lists every route and action and fails when one does not call it.
- CSP and security headers in `next.config.*` `headers()` or the proxy, for every path.
