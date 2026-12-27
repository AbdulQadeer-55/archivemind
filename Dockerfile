FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-urd && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir ".[ocr]"
RUN useradd --create-home app && chown app /app
USER app
EXPOSE 8000
CMD ["uvicorn", "archivemind.api:app", "--host", "0.0.0.0", "--port", "8000"]
