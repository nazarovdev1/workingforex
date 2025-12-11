#!/bin/bash
# ===================================================
#   SMC + AI TRADING BOT STARTUP SCRIPT
# ===================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "==================================================="
echo "  SMC + AI TRADING BOT STARTUP SCRIPT"
echo "==================================================="
echo ""

# Virtual environment faollashtirish
VENV_DIR="$HOME/tradingbot_venv"
if [ -d "$VENV_DIR" ]; then
    source "$VENV_DIR/bin/activate"
elif [ -f ".venv_activate" ]; then
    source .venv_activate
else
    echo "OGOHLANTIRISH: venv topilmadi. Avval setup_venv.sh ni ishga tushiring."
fi

echo "[1/2] Starting SMC + AI Analysis Server..."
python smc_server.py &
SMC_PID=$!

echo "Waiting 10 seconds for server to initialize..."
sleep 10

echo "[2/2] Starting Telegram Bot..."
echo "Bot is running! Check the 'SMC Server' window for analysis logs."
echo "Press Ctrl+C to stop the bot."

node index.js

# Ctrl+C bosilganda SMC serverni ham to'xtatish
kill $SMC_PID 2>/dev/null
