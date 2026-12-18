set -e
cd "$(dirname "$0")/.."

if [ -z "${1:-}" ]; then
  docker compose build
  docker compose up -d
else
  docker compose build "$1"
  docker compose up -d "$1"
fi