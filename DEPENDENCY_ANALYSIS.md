# Dependency Analysis for Docker Build

## Summary of Files and Modules Included

### 1. **Core API Files** (Required)
- `api.py` - FastAPI application entry point
- `api_without_gui.py` - Batch license plate processor
- `configParams.py` - Configuration parameters
- `config.ini` - Configuration file with model paths
- `crypto_utils.py` - Encryption utilities (referenced in imports)

### 2. **Helper Module** (`helper/`)
Includes text processing and Persian language utilities:
- `text_decorators.py` - Main file with functions:
  - `convert_english_to_persian()` - English to Persian conversion
  - `clean_license_plate_text()` - License plate text cleaning
  - **Dependencies in this file:**
    - `statistics` (stdlib)
    - `arabic_reshaper` (external)
    - `bidi.algorithm` (via python-bidi)
    - `difflib` (stdlib)
    - `itertools` (stdlib)
    - `configParams` (local)

- `jalali.py` - Jalali calendar utilities (not used in API)
- `persian_typer.py` - Persian text typing utilities (not used in API)
- `gui_maker.py` - GUI utilities (not used in API)

**Included in Docker**: ✅ (whole directory to be safe)

### 3. **AI Module** (`ai/`)
- `img_model.py` - Image processing functions
  - **Dependencies in this file:**
    - `cv2` (opencv-python)
    - `numpy`
    - `PIL` (Pillow)
    - `PySide6.QtGui` (NOT needed for API - removed from requirements)

**Included in Docker**: ✅

### 4. **Model Files** (`model/`)
- `plateYolo.pt` - YOLOv5 plate detection model
- `CharsYolo.pt` - YOLOv5 character recognition model
- `charmodel_11` reference in config (if available)

**Included in Docker**: ✅

### 5. **Additional Files**
- `vazir.ttf` - Persian font (for text rendering)
- `requirements-api.txt` - Optimized dependencies

**Included in Docker**: ✅

## External Dependencies (pip packages)

### Web Framework
- `fastapi` - REST API framework
- `uvicorn` - ASGI server
- `python-multipart` - Multipart form parsing

### Computer Vision
- `opencv-python` - Image processing
- `pillow` - Image handling
- `pillow-heif` - HEIC/HEIF format support

### Deep Learning
- `torch` - PyTorch (for models)
- `torchvision` - Vision utilities

### Data Processing
- `numpy` - Numerical operations
- `pandas` - Data handling

### Persian/Arabic Text
- `arabic-reshaper` - Arabic text reshaping
- `python-bidi` - Bidirectional text processing
- `persian` - Persian language utilities

### Utilities
- `pydantic` - Data validation
- `pydantic-core` - Pydantic core

## Files NOT Included (Not needed for API)

❌ GUI files:
- `enteries_window.py`
- `resident_view.py`
- `residents_edit.py`
- `residents_main.py`
- GUI UI files (*.ui in `gui/`)

❌ Database files:
- `database/` (contains SQLite databases)
- Database utilities not imported in API

❌ Streamlit app:
- `streamlit_app.py`

❌ Other utilities:
- `home-keras.py`, `home-yolo.py` - Test scripts
- `model_loader.py`, `model_encrypt.py` - Model loading utilities (encrypted model support, not used)

❌ Media files:
- `car_photos/` - Test images
- `icons/` - GUI icons
- `other photos/` - Reference images

❌ Training related:
- `iranis yolov8 trainer/` - Model training scripts

## Verification

All imported modules in the dependency chain have been verified:
1. ✅ `api.py` imports traced
2. ✅ `api_without_gui.py` imports traced
3. ✅ `helper/text_decorators.py` imports verified
4. ✅ `ai/img_model.py` imports verified
5. ✅ `configParams.py` - only ConfigParser (stdlib)
6. ✅ All external packages included in `requirements-api.txt`

## Notes

- PyTorch models (torch, torchvision) are large (~2GB) but necessary for inference
- CUDA support is automatically detected at runtime if available
- The `.dockerignore` file ensures only necessary files are copied
- Container includes health check endpoint at `/health`
