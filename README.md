# Tourism PMS Intelligence Portal

A dependency-free static prototype for tourism infrastructure monitoring. It includes a simulated project portfolio, deterministic schedule/cost/governance risk checks, milestone tracking, cited demo documents, corrective actions, report exports, and attributed location-reference photos.

## Run locally

From this directory, serve the files over HTTP:

```powershell
python -m http.server 8000
```

Open <http://localhost:8000> and sign in with one of the demo accounts shown on the sign-in screen. Progress and action records are fictional; user-added projects and action decisions are saved only in the current browser.

## Deploy

- **Vercel:** deploy this directory; [vercel.json](./vercel.json) configures the root as a static site.
- **GitHub Pages:** push to the repository's default `main` or `master` branch and enable **Settings → Pages → GitHub Actions**. The workflow validates the site, stages only static files, and publishes them.

See [DEPLOYMENT.md](./DEPLOYMENT.md) before connecting Supabase or using operational data.

## Validate

```powershell
python tools/validate_static_site.py
python tools/build_static_site.py
```

The static-site build output is written to the ignored `dist` directory.
