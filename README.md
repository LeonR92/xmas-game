# Xmas Hits game

Run each block in its own terminal window and keep it open. Stop a server with `Ctrl+C`.

## Start the game

### 1. Backend

```bash
cd ~/xmas-game/backend
uv run alembic upgrade head
uv run uvicorn --factory app.main:create_app --port 8000
```

The music (80s, 90s, 2000s, Modern or Mix) is chosen on the start page when you create a room.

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

`backend/.env` is not in git. It must point to the combined song list:

```
XMAS_DATABASE_URL=sqlite+aiosqlite:///./data/xmas-mix.db
XMAS_SONGS_SEED_PATH=../data/mix/songs.json
XMAS_PIPELINE_STATE_PATH=../data/mix/pipeline-state.json
```
