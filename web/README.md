# Edustain web app

The public face of Edustain: landing page (`/`) and the atlas (`/app`). Built with Next.js 16, React 19,
Tailwind CSS 4, Motion and hand-built SVG charts (d3-scale, d3-geo, world-atlas).

```powershell
npm install
npm run dev        # http://localhost:3000
npm run build      # production build (229 static pages)
npm run parity     # checks this app reproduces the Python engine's scores
```

Data comes from the Python engine: run `python src/export_web.py` in the repository root after any data or
scoring change. It writes `src/data/edustain.json` and `public/data/`.

The optional AI summary (`/api/brief`) uses Groq. Put `GROQ_API_KEY=...` in the repository root `.env`
(git-ignored). When deploying, set the same variable in the host's environment settings.
