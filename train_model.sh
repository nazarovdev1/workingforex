#!/bin/bash
# ========================================
#   AI Model O'qitish
# ========================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo ""
echo "========================================"
echo "   XAU/USD LSTM Model O'qitish"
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
    echo "XATO: venv topilmadi. Avval setup_venv.sh ni ishga tushiring."
    exit 1
fi

# Python versiyasini tekshirish
echo "Python: $(python --version)"
echo ""

# Model o'qitishni boshlash
echo "Model o'qitish boshlanmoqda..."
echo ""

python train_model.py

if [ $? -eq 0 ]; then
    echo ""
    echo "========================================"
    echo "   O'qitish muvaffaqiyatli yakunlandi!"
    echo "========================================"
    echo ""
    echo "Yangi model: models/model.h5"
    echo ""
    echo "Serverlarni qayta ishga tushiring:"
    echo "  ./restart_all_servers.sh"
else
    echo ""
    echo "========================================"
    echo "   O'qitishda xatolik yuz berdi!"
    echo "========================================"
fi
