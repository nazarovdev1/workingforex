#!/bin/bash
# ========================================
#   SMC Server ishga tushirish (Port 8000)
# ========================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo ""
echo "========================================"
echo "   SMC Server ishga tushirilmoqda (Port 8000)"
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

python -m uvicorn smc_server:app --host 0.0.0.0 --port 8000
