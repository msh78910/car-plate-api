# myapi.py
import gc
import os
import io
import asyncio
import threading
from typing import List, Dict, Any, Optional
from pathlib import Path
from fastapi import FastAPI, File, UploadFile, HTTPException, Depends, Header, Query, BackgroundTasks
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel
from PIL import Image, UnidentifiedImageError
from pillow_heif import register_heif_opener
from concurrent.futures import ThreadPoolExecutor
import torch

import api_without_gui as plate_api


register_heif_opener()  # HEIC/HEIF support
MAX_SIZE = 4096

# -------------- CONFIG --------------
API_KEY = os.environ.get("PLATE_API_KEY", "change_me")  # set in production via env 
# on the header => x-api-key: change_me 
MAX_FILE_SIZE = 10 * 1024 * 1024        # 10 MB per file
MAX_FILES = 200                         # max files per request
MAX_TOTAL_SIZE = 200 * 1024 * 1024      # 200 MB total per request
ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp", ".tif"}
ZIP_IMAGE_EXTS = ALLOWED_EXT
MAX_IMAGES_IN_ZIP = 500
INFERENCE_TIMEOUT = 30                  # seconds per image inference
MAX_WORKERS = int(os.environ.get("MAX_WORKERS", 4))
# ------------------------------------

# app = FastAPI(title="Plate Recognition API", version="1.0")

executor = ThreadPoolExecutor(max_workers=MAX_WORKERS)

# Global processor و lock برای thread safety
processor: Optional[plate_api.BatchLicensePlateProcessor] = None
processor_lock = threading.Lock()

# ---------- Models ----------
class Prediction(BaseModel):
    filename: str
    plate: Optional[str] = None
    error: Optional[str] = None
    confidence: Optional[float] = None

# ---------- Auth dependency ----------
async def api_key_required(x_api_key: str = Header(...)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return True

# ---------- Utility helpers ----------
def extension_ok(filename: Optional[str]) -> bool:
    if filename is None:
        return False
    _, ext = os.path.splitext(filename.lower())
    return ext in ALLOWED_EXT

async def read_limited(file: UploadFile, max_size: int):
    """Read file bytes but stop if bigger than max_size."""
    size = 0
    chunks = []
    while True:
        chunk = await file.read(65536)
        if not chunk:
            break
        size += len(chunk)
        if size > max_size:
            raise HTTPException(status_code=413, detail=f"File too large (> {max_size} bytes).")
        chunks.append(chunk)
    return b"".join(chunks)

def validate_image_bytes(b: bytes, filename: Optional[str]):
    try:
        Image.open(io.BytesIO(b)).verify()
    except UnidentifiedImageError:
        raise ValueError(f"File {filename} is not a valid image.")
    except Exception as e:
        raise ValueError(f"Image validation error for {filename}: {e}")

def load_and_normalize_image(file_bytes: bytes):
    try:
        img = Image.open(io.BytesIO(file_bytes))
    except Exception:
        raise ValueError("Invalid or unsupported image format")

    # Convert to RGB - تبدیل فرمت ها به فرمت مورد قبول مدل
    if img.mode != "RGB":
        img = img.convert("RGB")

    # Resize safely to avoid 8K images killing RAM
    img.thumbnail((MAX_SIZE, MAX_SIZE))

    return img

async def run_in_thread(fn, *args, **kwargs):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(executor, lambda: fn(*args, **kwargs))

# ---------- Placeholder model function ----------
# Should be fast, thread-safe, and return (plate_text, confidence)
def run_plate_model_sync(image_bytes: bytes) -> Dict[str, Any]:
    """
    Synchronous inference function placeholder.
      - decode bytes with OpenCV/PIL
      - run detection model -> crop plate region
      - run OCR -> produce text & confidence
      - return values
    """
    global processor
    if processor is None:
        raise RuntimeError("Model not initialized")

    PIL_img = load_and_normalize_image(image_bytes)

    try:
        # استفاده از lock برای thread safety
        with processor_lock:
            results = processor.process_full_car_images(PIL_img)
            # results = [{
            #     'plate_text': persian_text,
            #     'plate_text_english': clean_text,
            #     'confidence': char_conf,
            #     'plate_confidence': plate_coords['confidence'],
            #     'status': status
            # }]

        # استخراج نتایج
        if results and len(results) > 0:
            result = results[0]  # اولین نتیجه
            return {
                "plate": result.get("plate_text", ""),
                "confidence": result.get("confidence", 0.0)
            }
        else:
            return {"plate": "NO_PLATE_DETECTED", "confidence": 0.0}
    finally:
        pass

async def run_plate_model(image_bytes: bytes, timeout=INFERENCE_TIMEOUT):
    # Wrap sync model into async with timeout
    try:
        res = await asyncio.wait_for(run_in_thread(run_plate_model_sync, image_bytes), timeout)
        return res
    except asyncio.TimeoutError:
        raise RuntimeError("Model inference timed out.")
    except Exception as e:
        raise RuntimeError(f"Inference error: {e}")

# ---------- Endpoints ----------

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup - این قسمت قبل از شروع سرور اجرا می‌شود
    global processor
    processor = plate_api.BatchLicensePlateProcessor()
   
    try:
        yield  # اینجا سرور در حال اجرای معمولی است
    finally:
        # Shutdown - این قسمت هنگام خاموش کردن سرور اجرا می‌شود
        cleanup_models()

def cleanup_models():
    """پاک‌سازی مدل‌ها"""
    global processor
    if processor is not None:
        if hasattr(processor, 'modelPlate'):
            del processor.modelPlate
        if hasattr(processor, 'modelCharX'):
            del processor.modelCharX
        del processor
        processor = None
    
    # پاک‌سازی cacheهای PyTorch
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    
    # garbage collection
    gc.collect()

app = FastAPI(lifespan=lifespan)  

@app.post("/predict", response_model=List[Prediction])
async def predict(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    format: str = Query("json", pattern="^(json)$"),
    _: bool = Depends(api_key_required),
):
    """
    Accepts one or more image files in multipart/form-data.
    Returns a JSON array of predictions
    """
    if len(files) == 0:
        raise HTTPException(status_code=400, detail="No files uploaded.")
    if len(files) > MAX_FILES:
        raise HTTPException(status_code=413, detail=f"Too many files (max {MAX_FILES}).")

    total_size = 0
    results: List[Dict[str, Any]] = []

    # Read all files (but enforce per-file limit and total limit)
    # print(f"Processing {len(image_files)}")
    # print(f"Processing ({i}/{len(image_files)}): {image_file.name}")
    for f in files:
        if not extension_ok(f.filename):
            results.append({"filename": f.filename, "plate": None, "error": "Unsupported file extension."})
            continue
        content = await read_limited(f, MAX_FILE_SIZE) # bytes
        total_size += len(content)
        if total_size > MAX_TOTAL_SIZE:
            raise HTTPException(status_code=413, detail="Total upload size exceeded.")
        # validate image bytes
        try:
            validate_image_bytes(content, f.filename)
        except ValueError as e:
            results.append({"filename": f.filename, "plate": None, "error": str(e)})
            continue

        # schedule inference
        try:
            inf_res = await run_plate_model(content)
            results.append({"filename": f.filename, "plate": inf_res.get("plate"), "confidence": inf_res.get("confidence")})
        except Exception as e:
            results.append({"filename": f.filename, "plate": None, "error": str(e)})

    return JSONResponse(content=results)

# --------------------- MULTIPLE IMAGES ---------------------
# @app.post("/bulk")
# async def predict_bulk(files: list[UploadFile] = File(...)):
#     results = []

#     for file in files:
#         try:
#             content = await file.read()
#             img = load_and_normalize_image(content)
#             plate = predict_plate(img)

#             results.append({
#                 "filename": file.filename,
#                 "plate": plate
#             })

#         except Exception:
#             results.append({
#                 "filename": file.filename,
#                 "error": "Invalid or unsupported image"
#             })

#     return {"results": results}

# ---------- Health and metadata ----------
@app.get("/health")
async def health():
    return {"status": "ok"}


# Run with: uvicorn myapi:app --host 0.0.0.0 --port 8000
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8000, workers=1)
