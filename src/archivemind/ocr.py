"""Prepare scans of aged paper and read them with Tesseract."""

import shutil

import cv2
import numpy as np


class OcrUnavailable(RuntimeError):
    pass


def clean_scan(content: bytes) -> np.ndarray:
    gray = cv2.imdecode(np.frombuffer(content, np.uint8), cv2.IMREAD_GRAYSCALE)
    if gray is None:
        raise ValueError("Not a readable image")
    # Dividing by the blurred page removes stains and uneven lighting.
    size = max(31, (min(gray.shape) // 12) | 1)
    paper = cv2.medianBlur(cv2.dilate(gray, np.ones((7, 7), np.uint8)), min(size, 255))
    flat = cv2.divide(gray, paper, scale=255)
    return cv2.threshold(flat, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]


def read_scan(content: bytes, languages: str = "eng+urd") -> str:
    image = clean_scan(content)
    try:
        import pytesseract
    except ImportError as error:
        raise OcrUnavailable('Install OCR support: pip install ".[ocr]"') from error
    if not shutil.which("tesseract"):
        raise OcrUnavailable("The tesseract program is not installed")
    return pytesseract.image_to_string(image, lang=languages)
