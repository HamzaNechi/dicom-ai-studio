set -e
cd "$(dirname "$0")/.."
docker compose up -d --build
echo ""
echo "Frontend : http://localhost:3003"
echo "API      : http://localhost:8000"
echo "Swagger  : http://localhost:8000/docs"