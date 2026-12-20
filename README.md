# Tally Sync

    tally-sync/
      server/   FastAPI server: merchant JSON API + agent API
      frontend/ Next.js merchant UI
      agent/    Windows agent + installer scripts that produce TallySyncSetup.exe
      .github/  optional: builds the .exe on GitHub's Windows runners

## 1. Run the server (easiest: Docker)
    cd server
    # edit SECRET_KEY / passwords / PUBLIC_URL in docker-compose.yml
    docker compose up --build
    # open http://localhost:3000  -> Sign up

## 2. Test the agent WITHOUT building the exe
    cd agent
    # inside your Windows VM (or anywhere that can reach Tally), set:
    #   TALLYSYNC_API=http://<server-address>:8000
    # and %APPDATA%\TallySync\config.json  (or ~/.tallysync/config.json) with
    #   {"tally_url": "http://localhost:9000", "since": "2023-04-01"}
    python agent.py --no-tray
    # -> opens the browser -> verify the PC and click Connect PC -> choose companies on the dashboard

## 3. Build the real installer (needs Windows) - see agent/BUILD.md
    agent\build_windows.bat https://app.yourdomain.com
    copy agent\output\TallySyncSetup.exe  server\downloads\
    # the dashboard now shows "Download agent for Windows"

The Next.js frontend owns the merchant pages and proxies `/api/*` and `/v1/*`
traffic to FastAPI. FastAPI remains the database-backed service and continues
to own the agent ingestion API.

For production, deploy `server/` as a Render web service with a managed
PostgreSQL database, and deploy `frontend/` to Vercel. Set the Vercel
`BACKEND_URL` to the Render service URL, and set Render `PUBLIC_URL` to the
Vercel URL. See `server/README.md` for the required environment variables and
installer storage setup. On Render's free tier, host the Windows installer as
a GitHub Release asset and configure `INSTALLER_URL`.

## Pairing and recovery

Set the server's `PUBLIC_URL` to the Next.js origin reachable from the Windows PC.
Use that same origin for the installer so its dashboard shortcut and API proxy share a host.
For a VM, use a reachable host address instead of localhost. Set the frontend's
`BACKEND_URL` to FastAPI. Deploy the server before the new frontend.

The agent opens a ten-minute approval link. Sign in on that page, verify the
business, PC and code, then select **Connect PC**. Wait for the agent to check in
and choose **Choose companies**. Open a company in Tally and save your selection.
A fresh pairing starts a new sync history on the PC, so previously synced data
may be uploaded again.

If the page closes, right-click the Windows tray icon and select **Reopen approval page**.
Alternatively, choose **Enter a code** on the dashboard. Spaces, case and dashes
are optional. After expiry or denial select **Get a new code** in the tray.
Console users can restart the agent. If approval stalls, check the agent and
retry the page. Revoke unused device entries from the dashboard.
