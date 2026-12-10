#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
VENV_DIR="$BACKEND_DIR/.venv"

if command -v python3 >/dev/null 2>&1; then
    PYTHON=python3
elif command -v python >/dev/null 2>&1; then
    PYTHON=python
else
    echo "Python 3 is required. Install Python 3.12 or newer and try again." >&2
    exit 1
fi

if ! command -v npm >/dev/null 2>&1 || ! command -v node >/dev/null 2>&1; then
    echo "Node.js and npm are required. Install Node.js 20 or newer and try again." >&2
    exit 1
fi

if [ ! -f "$ROOT_DIR/.env" ]; then
    cp "$ROOT_DIR/.env.example" "$ROOT_DIR/.env"
    echo "Created .env from .env.example. Review its settings before continuing."
fi

if [ ! -f "$FRONTEND_DIR/.env" ]; then
    cp "$FRONTEND_DIR/.env.example" "$FRONTEND_DIR/.env"
    echo "Created frontend/.env from frontend/.env.example."
fi

if [ ! -x "$VENV_DIR/bin/python" ]; then
    echo "Creating the backend virtual environment..."
    "$PYTHON" -m venv "$VENV_DIR"
fi

echo "Installing/checking backend packages..."
"$VENV_DIR/bin/python" -m pip install -r "$BACKEND_DIR/requirements.txt"

if [ ! -x "$FRONTEND_DIR/node_modules/.bin/vite" ]; then
    echo "Installing frontend packages..."
    npm --prefix "$FRONTEND_DIR" install
fi

echo "Applying database migrations..."
(cd "$BACKEND_DIR" && "$VENV_DIR/bin/alembic" upgrade head)
echo "Seeding initial data..."
(cd "$BACKEND_DIR" && "$VENV_DIR/bin/python" -m app.scripts.seed)

API_PORT=$("$VENV_DIR/bin/python" -c 'import socket
for port in range(8000, 8100):
    with socket.socket() as s:
        try:
            s.bind(("127.0.0.1", port))
        except OSError:
            continue
        print(port)
        break
else:
    raise SystemExit("No free API port found between 8000 and 8099")')
echo "Starting SkillBridge AI at http://localhost:5173 (API: http://localhost:$API_PORT/docs)"
(cd "$BACKEND_DIR" && exec "$VENV_DIR/bin/uvicorn" app.main:app --reload --port "$API_PORT") &
API_PID=$!
(cd "$FRONTEND_DIR" && export VITE_API_URL="http://localhost:$API_PORT" && exec ./node_modules/.bin/vite --host 127.0.0.1 --strictPort) &
FRONTEND_PID=$!

cleanup() {
    kill "$API_PID" "$FRONTEND_PID" 2>/dev/null || true
    wait "$API_PID" "$FRONTEND_PID" 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

while true; do
    if ! kill -0 "$API_PID" 2>/dev/null; then
        wait "$API_PID" || status=$?
        echo "The backend server stopped."
        exit "${status:-1}"
    fi
    if ! kill -0 "$FRONTEND_PID" 2>/dev/null; then
        wait "$FRONTEND_PID" || status=$?
        echo "The frontend server stopped."
        exit "${status:-1}"
    fi
    sleep 1
done
