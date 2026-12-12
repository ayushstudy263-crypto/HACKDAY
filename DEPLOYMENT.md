# Deployment

## Static demo portal (Vercel)

The root folder is a dependency-free static site. Import this project in Vercel and set the project root to `HACKDEY` (the folder containing `index.html` and `vercel.json`). The checked-in `vercel.json` selects the **Other** framework, skips a build step, and serves the project root as the output directory. Do not override those settings in the Vercel dashboard. The configured security headers apply to the static site; `.vercelignore` excludes local Python environments and backend-only source.

The deployment uses the bundled fictional data and browser-only demo sign-in. Demo accounts and data are not an authentication system or a production source of truth. Do not use this mode for confidential or operational project data.

## GitHub Pages

The repository includes a GitHub Actions workflow that validates project data, photo mappings, and inline JavaScript before staging the static site. To publish, push to the repository's default `main` or `master` branch and select **Settings → Pages → Build and deployment → GitHub Actions**. The workflow publishes only the static portal files; it does not deploy the FastAPI scaffold. Pull requests run validation and build checks without publishing.

## Optional Supabase data

Set the project URL and **publishable/anon** key in `app.json` under `supabase`. Never put a Supabase service-role key or other server secret in `app.json`. Configure the referenced view and document table grants and row-level security before connecting real data. If the connection fails, the portal intentionally shows the bundled demo data and displays a warning.

## Backend and LLM status

The FastAPI files under `backend` are prototype scaffolding and are not part of the static Vercel deployment. Their query, report, recommendation, and project routes are placeholders; the browser copilot currently uses deterministic rules and does not call an LLM. Deploying those routes does not provide production authentication, live PMS access, or an LLM integration. Those require a secured API, verified user tokens and server-side provider credentials before a real-data pilot.

For local preview, run `python -m http.server 8000` from this folder and open `http://localhost:8000`. Serve over HTTP so the JSON configuration and photo mappings can be fetched.
