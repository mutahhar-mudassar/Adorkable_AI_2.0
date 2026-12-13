#!/usr/bin/env bash
# Start Adorkable AI in one container (Docker / Hugging Face Spaces / any Linux server).
#   backend  (FastAPI)   -> 127.0.0.1:8006  (internal only; the frontend calls it server-side)
#   frontend (Streamlit) -> 0.0.0.0:$PORT   (the public page, default 7860)
set -e
cd "$(dirname "$0")"
# This script starts the backend itself, so the frontend shouldn't start a second one
export ADORKABLE_NO_EMBEDDED_BACKEND=1

# The backend refuses to start outside development with the default secret.
if [ -z "${SECRET_KEY}" ] || [ "${SECRET_KEY}" = "adorkable-secret-key-32-chars-long" ]; then
  export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
  echo "SECRET_KEY was not set: using a random one (everyone is signed out when the app restarts)."
fi

# Demo accounts (skips them if they already exist)
python seed_demo_profiles.py

python -m uvicorn backend.main:app --host 127.0.0.1 --port 8006 &

cd frontend
exec python -m streamlit run app.py \
  --server.port "${PORT:-7860}" --server.address 0.0.0.0 --server.headless true \
  --browser.gatherUsageStats false
