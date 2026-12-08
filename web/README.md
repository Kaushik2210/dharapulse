# DharaPulse web

Next.js (App Router) + TypeScript. The 3D stage (react-three-fiber, custom
GLSL) lands in Phase 4; right now this is the animated shell with the design
tokens.

```bash
npm install
npm run dev      # http://localhost:3000
npm run lint
npx tsc --noEmit
npm run build
```

- Tokens: `styles/tokens.css` (all colours, type, spacing, motion).
- Design rules and the effect list: `../docs/design-system.md`.
- Every animation stops under `prefers-reduced-motion: reduce`.
