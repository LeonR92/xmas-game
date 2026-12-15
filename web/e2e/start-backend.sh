#!/bin/sh
# Starts the real backend on a fresh temporary database with the small test song list.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$HERE/.tmp"
rm -f "$HERE/.tmp/e2e.db"
export XMAS_DATABASE_URL="sqlite+aiosqlite:///$HERE/.tmp/e2e.db"
export XMAS_SONGS_SEED_PATH="$HERE/songs.json"
export XMAS_ADMIN_PASSPHRASE="e2e-review-passphrase"
# Do not read the real pipeline result that backend/.env may point at.
export XMAS_PIPELINE_STATE_PATH="$HERE/.tmp/none.json"
export PYTHONPATH=.
cd "$HERE/../../backend"
uv run alembic upgrade head
exec uv run python "$HERE/backend.py"
