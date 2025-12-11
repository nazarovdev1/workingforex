#!/bin/bash
# ========================================
#   SMC+AI Trading System qayta ishga tushirish
# ========================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo ""
echo "========================================"
echo "   Portlar tozalanmoqda..."
echo "========================================"
echo ""

# Avval serverlarni to'xtatish
./stop_all_servers.sh

echo ""
echo "========================================"
echo "   SMC+AI Trading System qayta ishga tushirilmoqda"
echo "========================================"
echo ""

# Kichik pauza
sleep 2

# Serverlarni qayta ishga tushirish
./start_all_servers.sh
