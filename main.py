import os
import uuid
import shutil
import subprocess
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Universal File-to-PDF Converter API")

UPLOAD_DIR = "uploads"
OUTPUT_DIR = "outputs"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Optional CORS support for web clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def convert_to_pdf(input_path: str, output_path: str):
    """Convert file to PDF using unoconv + LibreOffice."""
    try:
        cmd = [
            "unoconv",
            "--format", "pdf",
            "--output", output_path,
            input_path
        ]
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Conversion failed: {exc}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error during PDF conversion: {e}"
        )


@app.post("/convert", summary="Convert any file format to PDF")
async def convert_file_to_pdf(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded.")

    file_id = str(uuid.uuid4())
    input_path = os.path.join(UPLOAD_DIR, f"{file_id}_{file.filename}")
    output_path = os.path.join(OUTPUT_DIR, f"{file_id}.pdf")

    try:
        # Save uploaded file
        with open(input_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        # Convert
        convert_to_pdf(input_path, output_path)

        # Return PDF file
        return FileResponse(
            path=output_path,
            media_type="application/pdf",
            filename=f"{os.path.splitext(file.filename)[0]}.pdf",
        )

    finally:
        # Cleanup uploaded file (always executed)
        if os.path.exists(input_path):
            os.remove(input_path)
