import os
import uuid
import shutil
import subprocess
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse

app = FastAPI(title="Universal File-to-PDF Converter API")

UPLOAD_DIR = "uploads"
OUTPUT_DIR = "outputs"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)


def convert_to_pdf(input_path: str, output_path: str):
    """Convert any input file to PDF using unoconv."""
    try:
        subprocess.run(
            ["unoconv", "-f", "pdf", "-o", output_path, input_path],
            check=True
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Conversion failed: {e}")


@app.post("/convert", summary="Convert any file format to PDF")
async def convert_file_to_pdf(file: UploadFile = File(...)):
    # Generate unique file names
    file_id = str(uuid.uuid4())
    input_path = os.path.join(UPLOAD_DIR, f"{file_id}_{file.filename}")

    # Save uploaded file
    with open(input_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    output_path = os.path.join(OUTPUT_DIR, f"{file_id}.pdf")

    # Convert to PDF
    convert_to_pdf(input_path, output_path)

    # Return PDF
    return FileResponse(
        output_path,
        media_type="application/pdf",
        filename=f"{os.path.splitext(file.filename)[0]}.pdf"
    )
