#!/bin/bash
# ========================================
#   Python 3.12 Virtual Environment Yaratish
# ========================================

set -e

# Skript joylashgan papka
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo ""
echo "========================================"
echo "   Python 3.12 Virtual Environment"
echo "========================================"
echo ""

# Python 3.12 mavjudligini tekshirish
if command -v python3.12 &> /dev/null; then
    PYTHON_CMD="python3.12"
elif command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version 2>&1 | grep -oP '\d+\.\d+')
    if [[ "$PYTHON_VERSION" == "3.12" ]]; then
        PYTHON_CMD="python3"
    else
        echo "XATO: Python 3.12 topilmadi!"
        echo "O'rnatish uchun: sudo dnf install python3.12"
        exit 1
    fi
else
    echo "XATO: Python topilmadi!"
    echo "O'rnatish uchun: sudo dnf install python3.12"
    exit 1
fi

echo "Python versiyasi: $($PYTHON_CMD --version)"
echo ""

# Venv ni home papkasida yaratamiz (': belgisi muammosini hal qilish uchun)
# Chunki loyiha papkasi nomida ':' bor va Python buni qabul qilmaydi
VENV_NAME="tradingbot_venv"
VENV_DIR="$HOME/$VENV_NAME"

echo "Venv joylashuvi: $VENV_DIR"
echo ""

# Eski venv ni o'chirish (agar mavjud bo'lsa)
if [ -d "$VENV_DIR" ]; then
    echo "Eski venv o'chirilmoqda..."
    rm -rf "$VENV_DIR"
fi

# Yangi venv yaratish
echo "Virtual environment yaratilmoqda..."
$PYTHON_CMD -m venv "$VENV_DIR"

# Venv ni faollashtirish
echo "Virtual environment faollashtirilmoqda..."
source "$VENV_DIR/bin/activate"

# pip ni yangilash
echo "pip yangilanmoqda..."
pip install --upgrade pip

# Kerakli paketlarni o'rnatish
echo ""
echo "Kerakli paketlar o'rnatilmoqda..."
pip install -r "$SCRIPT_DIR/requirements.txt"

echo ""
echo "========================================"
echo "   O'rnatish tugadi!"
echo "========================================"
echo ""
echo "Virtual environment faollashtirish uchun:"
echo "  source $VENV_DIR/bin/activate"
echo ""
echo "Deaktivatlashtirish uchun:"
echo "  deactivate"
echo ""

# Aktivatsiya buyrug'ini faylga saqlash
echo "source $VENV_DIR/bin/activate" > "$SCRIPT_DIR/.venv_activate"
echo ""
echo "Tez faollashtirish uchun:"
echo "  source .venv_activate"
echo ""
