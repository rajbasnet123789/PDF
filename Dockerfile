FROM python:3.10-slim

# Install pandoc + LaTeX (for pypandoc PDF output)
RUN apt-get update && apt-get install -y \
    pandoc \
    texlive \
    texlive-latex-extra \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . /app

RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
