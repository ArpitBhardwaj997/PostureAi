# Deployment

## Web app (static files, no server code)
The `web/` folder is the whole app. Host it on any static host over **HTTPS** (browsers only allow the camera on
secure pages): GitHub Pages, Netlify, Cloudflare Pages, Vercel, S3 + CloudFront, or your own nginx.

1. Run `python scripts/download_models.py`. It puts `pose_landmarker_lite.task` and `face_landmarker.task` in `web/models/`.
2. **The model files are git-ignored by default.** For a Git-based host, remove the two `models/*.task` lines from
   `.gitignore` (about 14 MB, fine for Git) or upload `web/` directly.
3. Publish the contents of `web/` as the site root.
4. Check the host serves `.wasm` as `application/wasm` and `.js`/`.mjs` as JavaScript (all the hosts above do).
5. Optional headers: `Permissions-Policy: camera=(self)`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`.
   If you add a Content-Security-Policy, allow `'wasm-unsafe-eval'` in `script-src` and `blob:` in `worker-src`/`media-src`,
   and test the camera and detection before shipping it.

### Netlify / Cloudflare Pages
Build command: none. Publish directory: `web`.

### GitHub Pages
Push the repo, then Settings > Pages > deploy from branch, folder `/web` (or copy `web/` into a `docs/` folder).

### Phone testing without deploying
Camera access needs HTTPS, and `http://<your-pc-ip>:8000` is not secure. Either deploy to a free host, or tunnel the
local server with an HTTPS tunnel (for example `cloudflared tunnel --url http://localhost:8000`).

## Local development server
`python server/dev_server.py` serves `web/` at http://localhost:8000 (localhost counts as a secure context). It binds to
127.0.0.1 only and rejects other Host headers. `GET /api/health` and `GET /api/thresholds` are available.

## Desktop app
Run from source: `python desktop/main.py`. To make a standalone executable:
```
pip install pyinstaller
pyinstaller --noconfirm --windowed --name PostureAI --add-data "shared;shared" --add-data "models;models" --add-data "desktop/assets;desktop/assets" desktop/main.py
```
(use `:` instead of `;` in `--add-data` on macOS and Linux). Run it from the project root, after downloading the models.
`python_core/config.py` finds `shared/` and `models/` next to the code. In a frozen app they must sit next to the
executable's data folder, so test the packaged build before sharing it.
