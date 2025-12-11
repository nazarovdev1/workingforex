#!/bin/bash
# ========================================
#   Barcha serverlarni to'xtatish
# ========================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo ""
echo "========================================"
echo "   Serverlar to'xtatilmoqda..."
echo "========================================"
echo ""

# Saqlangan PID larni o'qish
if [ -f ".server_pids" ]; then
    echo "Saqlangan jarayonlar to'xtatilmoqda..."
    while read pid; do
        if kill -0 "$pid" 2>/dev/null; then
            echo "  To'xtatilmoqda PID: $pid"
            kill "$pid" 2>/dev/null
        fi
    done < .server_pids
    rm -f .server_pids
fi

# Portlar bo'yicha jarayonlarni to'xtatish
echo ""
echo "Portlar bo'yicha jarayonlarni tekshirish..."

# Port 5000 (Strategy Server)
PORT_5000_PID=$(lsof -ti :5000 2>/dev/null)
if [ -n "$PORT_5000_PID" ]; then
    echo "  Port 5000 to'xtatilmoqda (PID: $PORT_5000_PID)"
    kill $PORT_5000_PID 2>/dev/null
fi

# Port 5001 (AI Server)
PORT_5001_PID=$(lsof -ti :5001 2>/dev/null)
if [ -n "$PORT_5001_PID" ]; then
    echo "  Port 5001 to'xtatilmoqda (PID: $PORT_5001_PID)"
    kill $PORT_5001_PID 2>/dev/null
fi

# Port 8000 (SMC Server)
PORT_8000_PID=$(lsof -ti :8000 2>/dev/null)
if [ -n "$PORT_8000_PID" ]; then
    echo "  Port 8000 to'xtatilmoqda (PID: $PORT_8000_PID)"
    kill $PORT_8000_PID 2>/dev/null
fi

echo ""
echo "========================================"
echo "   Barcha serverlar to'xtatildi!"
echo "========================================"
echo ""
