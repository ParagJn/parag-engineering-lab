# GoPro Downloader

A local web app that copies every video from one day of your GoPro cloud library to a folder / external drive, or streams it straight to Google Drive with no local copy. Built because the gopro.com media library often fails on large files.

- **Pick what you want:** every video found is ticked by default; untick the ones you don't want. The button shows the count and size.
- **Test your token:** a **Test token** button (and an automatic test on paste) tells you if the GoPro token works before you start. Once verified, the token card collapses to a single line.
- **Resumable:** local downloads continue from a `.part` file; Drive uploads ask Google how much it really holds after any hiccup.
- **Verified:** a file is only shown as done after its exact byte count matches the source (and, for Drive, after Google confirms the stored size).
- **Live progress:** per-file and overall progress, speed and time remaining. Reloading the page picks a running transfer back up.
- **Parallel:** several files at once (default 3, up to 8).
- **Light / dark / system theme.**
- **Upload from this computer (v1.1):** pick files and folders with the Finder chooser (or paste a path) and upload them to Google Drive with the folder structure kept. See [Upload from this computer](#upload-from-this-computer).

## Run

```bash
./start.sh
```

Opens <http://127.0.0.1:8100>. Ctrl+C in the terminal stops it. The first run builds the UI (needs Node.js once: `brew install node`); after that only Python is used.

To rebuild after changing the UI: `./start.sh --build`.

## Use

1. Follow the on-page steps to copy your `gp_access_token` cookie from gopro.com, paste it and press **Test token**.
2. Pick the date and destination (local folder or Google Drive), then **Find videos**.
3. Untick anything you don't want and press **Download** / **Upload**. Files land in `<target>/<YYYY-MM-DD>/`.
4. If anything fails, **Run again** retries just those files (paste a fresh token first if yours expired).

## Upload from this computer

Switch to **From this computer** at the top of the page.

1. **Choose folders…** / **Choose files…** opens the normal Finder chooser (multi-select). You can also type or paste a path. Everything you pick is listed, with a count and total size, and you can remove items.
2. Pick the Google Drive folder (default `Uploads`). Your structure is kept: choosing `Trip` creates `Uploads/Trip/…`.
3. **Upload**. Progress is per file and overall, with speed and time left.

How it behaves:

- **Verified:** after each upload the app compares the file's MD5 with the checksum Google stored. A file only turns green if they match. Empty files are verified by size.
- **Safe to repeat:** a file already in Drive with the same content is skipped (matched by checksum, not just name). **Run again** therefore only sends what is new or missing. A changed file is left alone unless you choose **Replace changed files**, which updates the same Drive file in place (no duplicates).
- **Resumable:** an interrupted upload continues from what Google confirms it holds.
- **Edits are detected:** if a file changes while it is being uploaded (or after you picked it), it is reported as changed rather than uploaded as a mixed old/new file.
- **Left out automatically (and counted on screen):** hidden files (unless you tick *Include hidden files*), `.DS_Store` and similar junk, symlinks/shortcuts (never followed), and special files.
- **Never uploaded, even if you pick a parent folder:** files that look like credentials or keys (`.env`, `*.pem`, SSH keys, `.gdrive_token.json`, `client_secret*.json`, keychains) and folders such as `~/.ssh`, `~/.aws`, `~/Library`. System folders (`/System`, `/etc`, …) are refused.
- **Limits:** up to 20,000 files per upload (zip very large trees first). One transfer runs at a time.
- **macOS permissions:** the first time you pick Desktop, Documents, Downloads or an external drive, macOS may ask whether Terminal (or your terminal app) may access it. Allow it, or it shows *Permission denied* for those files.
- **Google Docs/Sheets already in Drive** are never touched, and the app can only see files it created (`drive.file` scope), so it cannot read or change anything else in your Drive.

## Google Drive setup (one time)

1. In Google Cloud Console create an OAuth client of type **Desktop app** (or Web with redirect URI `http://127.0.0.1:8100/oauth/callback`).
2. Put `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in `.env`, or use **Load OAuth JSON** in the app.
3. Click **Connect Google Drive**. The app asks only for the `drive.file` scope, so it can see just the files it creates.
4. Keep the consent screen's publishing status on **In production**. In *Testing* mode Google expires the refresh token after about 7 days.

## Project layout

```
server.py        Python backend (standard library only) + serves ./web
frontend/        React + TypeScript + Tailwind source (Vite)  ->  npm run build  ->  ./web
web/             built UI (generated, git-ignored)
start.sh         builds the UI if needed, then starts the server
```

Frontend commands (inside `frontend/`): `npm run dev` (hot reload; needs the Python server running for `/api`), `npm test`, `npm run typecheck`, `npm run build`.

## Security notes

- Listens on `127.0.0.1` only. Every `/api` call needs a per-launch token embedded in the page, plus Host, Origin and Sec-Fetch-Site checks, which blocks other websites and DNS-rebinding attacks.
- Strict Content-Security-Policy (no inline script or style, no `eval`), `nosniff`, `frame-ancestors 'none'`, `no-store`. Static files are served only from `web/`, with a path-traversal guard.
- The GoPro token lives in browser memory and server memory for the running job only. It is never written to disk and never logged. Error text shown or printed is redacted (no tokens, no signed URLs).
- Google OAuth uses PKCE and a one-time `state`. Tokens are stored in `.gdrive_token.json` with mode 600; **Disconnect** also revokes the token at Google.
- Bearer tokens are never forwarded on redirects. Download URLs must be `https` and public (set `GOPRO_DL_HOST_SUFFIXES` to also pin the allowed hosts).
- Local target folders are checked: absolute paths only, system folders refused, free space verified before starting, and files cannot be written outside the chosen folder.
- Uploads read files **read-only**; symlinks are never followed; credential-like files and folders are excluded at scan time and again if you pick one directly; the Finder chooser runs only from a page that holds the per-launch token.
- Request size, item count, thread count and open connections are all capped.
- **Frontend supply chain:** exact dependency versions pinned by `package-lock.json`; only versions published at least two weeks before they were added; install scripts disabled (`frontend/.npmrc`); `npm audit` clean at install time. Node is used to build only: nothing from `node_modules` runs at runtime.
- `.env`, `.gdrive_token.json` and `client_secret*.json` are git-ignored.

## Notes

- GoPro has **no official public API**. This uses the same endpoints the gopro.com media library uses, so it may break if GoPro changes them. Your GoPro token is also a login for your whole GoPro account: log out of gopro.com when you're done.
- The date match uses this Mac's local timezone (GoPro stores capture times in UTC).
- Settings (optional, in `.env`): `GOPRO_APP_PORT`, `GOPRO_DEFAULT_DEST`, `GOPRO_DEFAULT_DRIVE_DEST`, `GOPRO_DL_HOST_SUFFIXES`.
- Prototype: personal-use tool, not a multi-user service.
