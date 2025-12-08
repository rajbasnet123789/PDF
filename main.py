import os
import uuid
import shutil
import mimetypes
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse

import pypandoc
from PIL import Image

# ---------------------- App setup ---------------------- #

app = FastAPI(title="Universal File-to-PDF Converter API")

UPLOAD_DIR = "uploads"
OUTPUT_DIR = "outputs"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)


# ---------------------- Helpers ------------------------ #

OFFICE_EXTENSIONS = {
    ".doc", ".docx", ".odt", ".rtf",
    ".html", ".htm", ".md", ".markdown",
    ".txt", ".epub", ".tex", ".rst"
}

IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".gif",
    ".bmp", ".tiff", ".tif", ".webp"
}


def get_extension(filename: str) -> str:
    return os.path.splitext(filename)[1].lower()


def is_office_like(ext: str) -> bool:
    return ext in OFFICE_EXTENSIONS


def is_image(ext: str) -> bool:
    return ext in IMAGE_EXTENSIONS


def is_pdf(ext: str) -> bool:
    return ext == ".pdf"


def convert_office_to_pdf(input_path: str, output_path: str):
    """
    Convert office/text-like formats to PDF using Pandoc via pypandoc.
    Requires pandoc + LaTeX engine installed in the container/host.
    """
    try:
        pypandoc.convert_file(input_path, "pdf", outputfile=output_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Office conversion failed: {e}")


def convert_image_to_pdf(input_path: str, output_path: str):
    """
    Convert raster images (JPG, PNG, etc.) to a single-page PDF using Pillow.
    """
    try:
        image = Image.open(input_path)
        # Pillow requires RGB or L mode for PDF
        if image.mode in ("RGBA", "P"):
            image = image.convert("RGB")
        image.save(output_path, "PDF", resolution=300.0)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Image conversion failed: {e}")


def convert_with_external_service(input_path: str, output_path: str):
    """
    Placeholder for formats not handled locally (e.g., PPTX, XLSX, video, etc.).
    You can integrate CloudConvert, PDF.co, or any other SaaS here.
    For now, we raise an error.
    """
    raise HTTPException(
        status_code=415,
        detail="This file type is not supported by the local converter. "
               "Integrate an external service here for full coverage."
    )


def choose_converter(input_path: str, output_path: str, ext: str):
    """
    Router that selects the appropriate conversion method based on file extension.
    """
    if is_pdf(ext):
        # If input is already PDF, just copy it to output path
        shutil.copyfile(input_path, output_path)
    elif is_image(ext):
        convert_image_to_pdf(input_path, output_path)
    elif is_office_like(ext):
        convert_office_to_pdf(input_path, output_path)
    else:
        # Fallback – not supported locally
        convert_with_external_service(input_path, output_path)


# ---------------------- API Endpoint ------------------- #

@app.post("/convert", summary="Convert an uploaded file to PDF")
async def convert_file_to_pdf(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided.")

    ext = get_extension(file.filename)
    if not ext:
        raise HTTPException(status_code=400, detail="File extension is required to determine type.")

    # Generate unique IDs for input and output
    file_id = str(uuid.uuid4())
    input_filename = f"{file_id}_{file.filename}"
    input_path = os.path.join(UPLOAD_DIR, input_filename)
    output_filename = f"{file_id}.pdf"
    output_path = os.path.join(OUTPUT_DIR, output_filename)

    # Save uploaded file to disk
    try:
        with open(input_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save uploaded file: {e}")
    finally:
        await file.close()

    # Do conversion
    choose_converter(input_path, output_path, ext)

    # Check output exists
    if not os.path.exists(output_path):
        raise HTTPException(status_code=500, detail="Conversion failed: no output PDF generated.")

    # Return PDF to client
    download_name = f"{os.path.splitext(file.filename)[0]}.pdf"
    return FileResponse(
        output_path,
        media_type="application/pdf",
        filename=download_name
    )
