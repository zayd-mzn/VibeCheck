# VibeCheck frontend

React, TypeScript, Tailwind and Vite. Languages, scan steps, limits and example repositories come
from the backend (`GET /api/meta`), so they are never listed here. The visual brief is in
[DESIGN.md](DESIGN.md).

```bash
pnpm install
pnpm dev      # http://localhost:5173, forwards /api and /ws to http://localhost:8000
pnpm test
pnpm build    # type-checks, then builds
```

Set `API_PROXY_TARGET` to develop against a backend elsewhere. Set `VITE_API_URL` at build time only
if the API will live on a different origin in production.

| Path | Contents |
|---|---|
| `src/screens` | Landing, scan progress, report |
| `src/components` | Scan form, finding card, shared controls |
| `src/lib` | API client, formatting and exports, types, storage |
