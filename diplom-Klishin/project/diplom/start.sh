#!/bin/bash
set -e

echo "🚀 Запуск ServerOS..."

# Проверка docker
if ! command -v docker &>/dev/null; then
  echo "❌ Docker не установлен. Установи: https://docs.docker.com/engine/install/ubuntu/"
  exit 1
fi

# Проверка docker compose
if ! docker compose version &>/dev/null 2>&1; then
  echo "❌ Docker Compose не найден."
  exit 1
fi

docker compose up -d --build

echo ""
echo "✅ ServerOS запущен!"
echo ""
IP=$(hostname -I | awk '{print $1}')
echo "  🖥  Панель:  http://$(hostname -I | awk '{print $1}'):8080"
echo "  🔌 API:     http://$(hostname -I | awk '{print $1}'):8000"
echo ""
echo "Остановить:  docker compose down"
echo "Логи:        docker compose logs -f"
