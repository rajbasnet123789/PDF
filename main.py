import os
import uuid
import shutil
import subprocess
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse

app = FastAPI()

UPLOAD_DIR = "uploads"
OUTPUT_DIR = "outputs"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

def libreoffice_convert(input_file: str, output_dir: str):
    """
    Convert any supported format to PDF using LibreOffice in headless mode.
    """
    try:
        subprocess.run([
            "soffice",
            "--headless",
            "--convert-to", "pdf",
            "--outdir", output_dir,
            input_file
        ], check=True)
    except subprocess.CalledProcessError:
        raise HTTPException(status_code=500, detail="LibreOffice conversion failed")


@app.post("/convert")
async def convert_file(file: UploadFile = File(...)):
    file_id = uuid.uuid4().hex
    
    input_path = os.path.join(UPLOAD_DIR, f"{file_id}_{file.filename}")

    with open(input_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Convert using LibreOffice
    libreoffice_convert(input_path, OUTPUT_DIR)

    output_pdf = os.path.join(
        OUTPUT_DIR,
        os.path.splitext(f"{file_id}_{file.filename}")[0] + ".pdf"
    )

    if not os.path.exists(output_pdf):
        raise HTTPException(status_code=500, detail="PDF output was not created")

    return FileResponse(
        output_pdf,
        media_type="application/pdf",
        filename=os.path.splitext(file.filename)[0] + ".pdf"
    )
