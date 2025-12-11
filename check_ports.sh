#!/bin/bash
# ========================================
#   Band qilingan portlarni tekshirish
# ========================================

echo ""
echo "========================================"
echo "   Band qilingan portlarni tekshirish"
echo "========================================"
echo ""

echo "5000 port uchun jarayon:"
lsof -i :5000 2>/dev/null || ss -tlnp | grep :5000 || echo "  Bo'sh"
echo ""

echo "5001 port uchun jarayon:"
lsof -i :5001 2>/dev/null || ss -tlnp | grep :5001 || echo "  Bo'sh"
echo ""

echo "8000 port uchun jarayon:"
lsof -i :8000 2>/dev/null || ss -tlnp | grep :8000 || echo "  Bo'sh"
echo ""

echo "Barcha LISTEN holatidagi portlar:"
ss -tlnp 2>/dev/null || netstat -tlnp 2>/dev/null
echo ""
