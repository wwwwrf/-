# منصة تحليل الأسهم المؤسسي — Backend

## تشغيل الخادم

### 1. تثبيت المتطلبات

```bash
cd stock_analysis
pip install -r requirements.txt
```

> **ملاحظة:** إذا فشل تثبيت `multitasking` بسبب مشكلة في البناء، قم بإنشاء
> ملف stub يدوياً (راجع قسم استكشاف الأخطاء أدناه).

### 2. تشغيل الخادم

```bash
cd stock_analysis
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

الخادم سيعمل على: `http://localhost:8000`

### 3. واجهة التوثيق التفاعلية

- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:**      `http://localhost:8000/redoc`

---

## نقاط النهاية (API Endpoints)

| الطريقة | المسار              | الوصف                      |
|---------|---------------------|----------------------------|
| GET     | `/`                 | معلومات المنصة             |
| GET     | `/health`           | فحص صحة الخادم             |
| POST    | `/analyze`          | تحليل سهم (body JSON)      |
| GET     | `/analyze/{ticker}` | تحليل سهم عبر URL          |

### مثال — POST

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"ticker": "AAPL", "include_raw_data": false}'
```

### مثال — GET

```bash
curl http://localhost:8000/analyze/MSFT
```

---

## هيكل المشروع

```
stock_analysis/
├── main.py                    # تطبيق FastAPI الرئيسي
├── config.py                  # إعدادات المنصة والأوزان
├── requirements.txt
├── models/
│   └── schemas.py             # نماذج Pydantic للطلب والاستجابة
├── data/
│   ├── fetcher.py             # جلب البيانات من Yahoo Finance
│   └── validator.py           # التحقق من اكتمال البيانات
├── analysis/
│   ├── financial_strength.py  # A: القوة المالية (ROIC، الهوامش، الديون)
│   ├── growth.py              # B: النمو (الإيرادات، الأرباح)
│   ├── earnings_quality.py    # C: جودة الأرباح (CFO/NI، الاستحقاقات)
│   ├── valuation.py           # D: التقييم (P/E، EV/EBITDA)
│   └── risk.py                # E: المخاطر (الديون، الهوامش، الأعلام الحمراء)
├── scoring/
│   └── scorer.py              # نظام النقاط الموزون
├── decision/
│   └── engine.py              # محرك القرار (شراء / مراقبة / تجنب)
└── output/
    └── formatter.py           # تنسيق الاستجابة العربية النهائية
```

---

## نظام التقييم

| المعيار          | الوزن |
|-----------------|-------|
| جودة الأرباح    | 30%   |
| النمو           | 25%   |
| القوة المالية   | 20%   |
| التقييم         | 15%   |
| المخاطر         | 10%   |

### معايير القرار

| النتيجة    | القرار   |
|-----------|---------|
| > 80      | شراء    |
| 60 – 80   | مراقبة  |
| < 60      | تجنب    |
