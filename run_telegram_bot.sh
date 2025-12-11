#!/bin/bash
# ============================================================
#   TELEGRAM BOT ISHGA TUSHIRISH
# ============================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "============================================================"
echo "  TELEGRAM BOT ISHGA TUSHIRISH"
echo "============================================================"
echo ""

echo "[1/2] SMC Server tekshirilmoqda..."
sleep 2

# SMC Server mavjudligini tekshirish
if ! curl -s http://127.0.0.1:8000/health > /dev/null 2>&1; then
    echo ""
    echo "XATO: SMC Server ishlamayapti!"
    echo "Iltimos, avval SMC serverni ishga tushiring:"
    echo "  ./start_smc_server.sh"
    echo ""
    exit 1
fi

echo ""
echo "[2/2] Telegram Bot ishga tushirilmoqda..."
echo ""
echo "============================================================"
echo "Bot ishlayapti! Telegram'da /start bosing."
echo "SMC Server loglarini ko'rish uchun boshqa terminal oching."
echo "Bot to'xtatish uchun Ctrl+C bosing."
echo "============================================================"
echo ""

node index.js
