from math import cos, radians, sin
from pathlib import Path

import cv2
import fitz  # type: ignore
import numpy as np
from PyPDF2 import PageObject, PdfReader, PdfWriter, Transformation


def projection_histogram(bimg: np.ndarray, axis: int = 1) -> np.ndarray:
    # bimg is 0/255; convert to 1 for ink pixels to avoid uint8 underflow.
    ink = (255 - bimg) // 255
    return np.sum(ink, axis=axis)


def page_to_cv2(page: fitz.Page, zoom: float = 2) -> np.ndarray:
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
    return cv2.cvtColor(img, cv2.COLOR_RGB2BGR) if pix.n >= 3 else img


def detect_skew_angle(page: fitz.Page, vertical: bool = False) -> float:
    img = page_to_cv2(page, zoom=2)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    bimg = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 9, 10
    )
    axis = 0 if vertical else 1

    def score_for(angle: float) -> float:
        h, w = bimg.shape[:2]
        center = (w / 2.0, h / 2.0)
        mat = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(
            bimg,
            mat,
            (w, h),
            flags=cv2.INTER_NEAREST,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(255.0,),
        )
        hist = projection_histogram(rotated, axis=axis)
        return float(np.var(hist))

    coarse_angles = np.arange(-5.0, 5.1, 0.5)
    coarse_scores = [score_for(a) for a in coarse_angles]
    best_angle = float(coarse_angles[int(np.argmax(coarse_scores))])

    fine_angles = np.arange(best_angle - 0.5, best_angle + 0.51, 0.1)
    fine_scores = [score_for(a) for a in fine_angles]
    best_fine = float(fine_angles[int(np.argmax(fine_scores))])

    return best_fine


def tilt(page: PageObject, angle: float) -> None:
    width = float(page.mediabox.width)
    height = float(page.mediabox.height)

    theta = radians(angle)
    cos_t = cos(theta)
    sin_t = sin(theta)

    new_width = abs(width * cos_t) + abs(height * sin_t)
    new_height = abs(width * sin_t) + abs(height * cos_t)

    cx, cy = width / 2.0, height / 2.0
    tx, ty = new_width / 2.0, new_height / 2.0

    transform = Transformation().translate(-cx, -cy).rotate(angle).translate(tx, ty)
    page.add_transformation(transform)

    page.mediabox.lower_left = (0, 0)
    page.mediabox.upper_right = (new_width, new_height)
    page.cropbox.lower_left = (0, 0)
    page.cropbox.upper_right = (new_width, new_height)


def deskew(file: Path, output_path: Path, page_from: int, vertical: bool) -> None:
    reader = PdfReader(file)
    writer = PdfWriter()
    doc = fitz.open(file)

    for i, page in enumerate(reader.pages):
        n = i + 1
        if page_from <= n:
            angle = detect_skew_angle(doc[i], vertical=vertical)
            print(f"ページ {n}: 傾き検出 {angle:.2f} 度")
            tilt(page, angle)
        writer.add_page(page)

    with open(output_path, "wb") as f:
        writer.write(f)

    print("PDFの回転処理が完了しました:", output_path)
