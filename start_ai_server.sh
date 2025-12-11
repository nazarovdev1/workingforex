#!/bin/bash
# ========================================
#   AI Server ishga tushirish (Port 5001)
# ========================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo ""
echo "========================================"
echo "   AI Server ishga tushirilmoqda (Port 5001)"
echo "========================================"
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

python ai_server.py
