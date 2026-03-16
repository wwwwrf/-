#!/bin/bash
# سكريبت إعداد البيئة - Environment Setup Script
# يُستخدم لتثبيت المتطلبات في حال كانت هناك مشاكل مع الإصدارات

echo "=== إعداد بيئة محلل الأسهم ==="

# تثبيت المتطلبات الأساسية
pip install pandas numpy requests rich tabulate python-dateutil --no-deps 2>/dev/null || \
pip install pandas numpy requests rich tabulate python-dateutil --break-system-packages 2>/dev/null

# تثبيت yfinance بدون multitasking (نثبته يدوياً)
pip install yfinance --no-deps 2>/dev/null || \
pip install yfinance --no-deps --break-system-packages 2>/dev/null

# تثبيت باقي متطلبات yfinance
pip install pytz websockets protobuf frozendict peewee platformdirs curl_cffi beautifulsoup4 lxml 2>/dev/null || true

# إذا فشل تثبيت multitasking تلقائياً، يمكن تثبيته يدوياً
python3 -c "import multitasking" 2>/dev/null || {
    echo "تثبيت multitasking يدوياً..."
    pip download multitasking --no-deps -d /tmp/mt_pkg 2>/dev/null
    cd /tmp && tar xzf /tmp/mt_pkg/multitasking-*.tar.gz 2>/dev/null
    SITE=$(python3 -c "import site; print(site.getsitepackages()[0])")
    cp -r /tmp/multitasking-*/multitasking "$SITE/" 2>/dev/null || \
    cp -r /tmp/multitasking-*/multitasking ~/.local/lib/python3.*/site-packages/ 2>/dev/null
    cd -
}

# التحقق
python3 -c "import yfinance; import rich; import pandas; print('✓ جميع المكتبات جاهزة')" && \
echo "" && \
echo "=== الإعداد مكتمل. شغّل: python3 main.py AAPL ===" || \
echo "⚠ بعض المكتبات قد لا تكون مثبتة. جرب: pip install -r requirements.txt"
