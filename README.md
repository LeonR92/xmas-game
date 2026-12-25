# Xmas 80s game

Run each block in its own terminal window and keep it open. Stop a server with `Ctrl+C`.

## Start the game

### 1. Backend (pick one song list)

Top 100 of the 80s:

```bash
cd ~/xmas-game/backend
uv run --env-file .env.80s-top alembic upgrade head
uv run --env-file .env.80s-top uvicorn --factory app.main:create_app --port 8000
```

90s:

```bash
cd ~/xmas-game/backend
uv run --env-file .env.90s alembic upgrade head
uv run --env-file .env.90s uvicorn --factory app.main:create_app --port 8000
```

All 80s songs:

```bash
cd ~/xmas-game/backend
uv run alembic upgrade head
uv run uvicorn --factory app.main:create_app --port 8000
```

To change the list, stop the backend and start it with another one. This ends the current room.

### 2. Web app (pick one)

Public address, https://xmas.lrproject.uk (the Cloudflare tunnel starts by itself when the Mac boots):

```bash
cd ~/xmas-game/web
bun run build
E2E_BACKEND=http://127.0.0.1:8000 E2E_WEB_PORT=4173 bun e2e/serve.ts
```

Home Wi-Fi only:

```bash
cd ~/xmas-game/web
bun run dev --host 0.0.0.0 --port 3000
```

Then open http://macbook-pro-von-leon.local:3000, or http://localhost:3000 on the Mac.
Do not use the IP address (`192.168.x.x`): YouTube refuses to play the songs there.

## First time only

```bash
cd ~/xmas-game/web
bun install
```

The `.env.*` files in `backend/` are not in git. If one is missing, create it with these three lines
(example for `backend/.env.90s`; for `.env.80s-top` use `80s-top` in place of `90s`):

```
XMAS_DATABASE_URL=sqlite+aiosqlite:///./data/xmas-90s.db
XMAS_SONGS_SEED_PATH=../data/90s/songs.json
XMAS_PIPELINE_STATE_PATH=../data/90s/pipeline-state.json
```

In a new 90s database, the songs marked "needs check" are skipped until you approve them on `/review`.
