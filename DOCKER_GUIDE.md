# Docker Build Guide for Persian License Plate Recognition API

## Overview
یک `Dockerfile` بهینه‌شده برای اجرای API شناسایی پلاک خودروی ایرانی در Docker.

## ساختار فایل‌های شامل شده

### فایل‌های اصلی API:
- `api.py` - API اصلی (نقطه ورود)
- `api_without_gui.py` - پردازشگر دسته‌ای تشخیص پلاک
- `configParams.py` - پارامترهای تنظیم
- `config.ini` - فایل پیکربندی

### دایرکتوری‌های کپی‌شده:
- `helper/` - توابع کمکی (استخراج متن، تبدیل‌ها و غیره)
- `ai/` - مدل‌های AI (پردازش تصویر)
- `model/` - فایل‌های مدل YOLOv5 (plateYolo.pt, CharsYolo.pt)

### فایل‌های اضافی:
- `vazir.ttf` - فونت فارسی برای رندر متن
- `crypto_utils.py` - توابع رمزنگاری (اگر نیاز باشد)

## Build کردن Image

```bash
# ساخت image
docker build -t persian-license-plate-api:latest .

# با تگ خاص
docker build -t persian-license-plate-api:v1.0 .
```

## اجرای Container

```bash
# اجرای ساده
docker run -p 8000:8000 persian-license-plate-api:latest

# با Environment Variable برای API Key
docker run -p 8000:8000 \
  -e PLATE_API_KEY="your_secret_key" \
  persian-license-plate-api:latest

# با تعداد Workers بیشتر
docker run -p 8000:8000 \
  -e MAX_WORKERS=8 \
  persian-license-plate-api:latest

# در حالت Detached
docker run -d -p 8000:8000 \
  --name plate-api \
  -e PLATE_API_KEY="your_secret_key" \
  persian-license-plate-api:latest
```

## متغیرهای Environment

- `PLATE_API_KEY` (default: "change_me") - کلید امنیتی API
- `MAX_WORKERS` (default: 4) - تعداد workers برای ThreadPoolExecutor

## Test کردن API

```bash
# بررسی وضعیت سلامت
curl http://localhost:8000/health

# تست شناسایی پلاک
curl -X POST http://localhost:8000/predict \
  -H "x-api-key: your_secret_key" \
  -F "files=@path/to/image.jpg"
```

## نکات مهم

1. **مدل‌های لازم**: فایل‌های مدل (`plateYolo.pt`, `CharsYolo.pt`) باید در دایرکتوری `model/` موجود باشند.

2. **config.ini**: این فایل در runtime باید قابل دسترسی باشد و مسیرهای صحیح را داشته باشد.

3. **بهینه‌سازی حجم**: این Dockerfile از `python:3.10-slim` استفاده می‌کند که حجم image را کم می‌کند.

4. **Health Check**: Container دارای health check است که هر 30 ثانیه endpoint `/health` را چک می‌کند.

5. **Multi-stage Build**: می‌توانید برای بهتری‌سازی بیشتر از multi-stage build استفاده کنید (در صورت نیاز).

## اندازه Image

حدودی 3-4 GB (بسته به مدل‌های PyTorch)

## Requirements بهینه شده

فایل `requirements-api.txt` فقط dependencies لازم برای API را شامل می‌شود:
- FastAPI و Uvicorn
- PyTorch و TorchVision
- OpenCV
- Pillow و پیش‌افزودن‌های آن
- پردازش متن فارسی

