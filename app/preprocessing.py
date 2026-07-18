"""preprocessing.py — Prétraitement d'image avant OCR (OpenCV)."""

import cv2
import numpy as np


def load_and_grayscale(image_path: str) -> np.ndarray:
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Impossible de lire l'image : {image_path}")
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def upscale_if_small(gray: np.ndarray, min_width: int = 1200) -> np.ndarray:
    h, w = gray.shape
    if w < min_width:
        scale = min_width / w
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    return gray


def denoise(gray: np.ndarray) -> np.ndarray:
    return cv2.bilateralFilter(gray, d=9, sigmaColor=75, sigmaSpace=75)


def binarize(gray: np.ndarray) -> np.ndarray:
    return cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        blockSize=31,
        C=15,
    )


def deskew(binary: np.ndarray) -> np.ndarray:
    coords = np.column_stack(np.where(binary < 255))
    if len(coords) < 10:
        return binary

    rect = cv2.minAreaRect(coords)
    angle = rect[-1]
    (rw, rh) = rect[1]

    # Normalisation robuste, indépendante de la convention d'angle OpenCV :
    # on ramène toujours l'angle dans l'intervalle [-45, 45]
    if rw < rh:
        angle = angle - 90

    # Garde-fou : une vraie photo de carte n'est jamais inclinée de plus de
    # 15°. Un angle plus grand = erreur de détection -> on ignore la rotation
    # plutôt que de risquer un flip à 90°.
    if abs(angle) < 0.5 or abs(angle) > 15:
        return binary

    (h, w) = binary.shape
    center = (w // 2, h // 2)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(
        binary, matrix, (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
    return rotated


def preprocess_pipeline(image_path: str, output_path: str | None = None) -> np.ndarray:
    gray = load_and_grayscale(image_path)
    gray = upscale_if_small(gray)
    denoised = denoise(gray)
    #binary = binarize(denoised)
    final = deskew(denoised)

    if output_path:
        cv2.imwrite(output_path, final)

    return final