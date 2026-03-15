#!/bin/bash
echo ""
echo "================================================"
echo "  ShopFlow - Starting Server..."
echo "================================================"
echo ""
if command -v python3 &>/dev/null; then PY=python3; PIP=pip3
elif command -v python &>/dev/null; then PY=python; PIP=pip
else echo "ERROR: Python not installed. Download from python.org"; read -p "Press Enter..."; exit 1; fi
$PY -c "from cryptography import x509" 2>/dev/null || $PIP install cryptography -q
$PY server.py
