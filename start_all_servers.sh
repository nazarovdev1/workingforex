#!/bin/bash
# ========================================
#   SMC+AI Trading System ishga tushirish
# ========================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo ""
echo "========================================"
echo "   SMC+AI Trading System ishga tushirilmoqda"
echo "========================================"
echo ""

# Virtual environment faollashtirish
VENV_DIR="$HOME/tradingbot_venv"
if [ -d "$VENV_DIR" ]; then
    echo "Virtual environment faollashtirilmoqda..."
    source "$VENV_DIR/bin/activate"
elif [ -f ".venv_activate" ]; then
    source .venv_activate
else
    echo "OGOHLANTIRISH: venv topilmadi. Avval setup_venv.sh ni ishga tushiring."
fi

# Background da serverlarni ishga tushirish
echo "1/4 - Strategy Server (Port 5000) ishga tushirilmoqda..."
python strategy_server.py &
STRATEGY_PID=$!
echo "      PID: $STRATEGY_PID"

sleep 2

echo ""
echo "2/4 - AI Server (Port 5001) ishga tushirilmoqda..."
python ai_server.py &
AI_PID=$!
echo "      PID: $AI_PID"

sleep 2

echo ""
echo "3/4 - SMC Server (Port 8000) ishga tushirilmoqda..."
python -m uvicorn smc_server:app --host 0.0.0.0 --port 8000 &
SMC_PID=$!
echo "      PID: $SMC_PID"

sleep 3

echo ""
echo "4/4 - Telegram Bot ishga tushirilmoqda..."
node index.js &
BOT_PID=$!
echo "      PID: $BOT_PID"

echo ""
echo "========================================"
echo "   Barcha serverlar ishga tushirildi!"
echo "========================================"
echo ""
echo "Serverlar:"
echo "- Strategy Server: http://localhost:5000 (PID: $STRATEGY_PID)"
echo "- AI Server: http://localhost:5001 (PID: $AI_PID)"
echo "- SMC Server: http://localhost:8000 (PID: $SMC_PID)"
echo "- Telegram Bot: (PID: $BOT_PID)"
echo ""
echo "Serverlarni to'xtatish uchun: ./stop_all_servers.sh"
echo "Yoki: kill $STRATEGY_PID $AI_PID $SMC_PID $BOT_PID"
echo ""

# PID larni faylga saqlash
echo "$STRATEGY_PID" > .server_pids
echo "$AI_PID" >> .server_pids
echo "$SMC_PID" >> .server_pids
echo "$BOT_PID" >> .server_pids

# Foreground da kutish (Ctrl+C bilan to'xtatish uchun)
echo "To'xtatish uchun Ctrl+C bosing..."
wait
