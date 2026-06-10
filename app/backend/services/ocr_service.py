"""
ocr_service.py
─────────────────────────────────────────────────────────────────
OCR Layer — Real Image Text Extraction via Gemini Vision

Uses Gemini's multimodal capability to extract text from images.
No extra API key needed — same GEMINI_API_KEY used throughout.

Supports: JPG, PNG, JPEG, WEBP, BMP
Falls back to mock text if Gemini Vision fails or key is missing.
"""

import os
import base64
from typing import Optional
from app.backend.utils.logger import get_logger

logger = get_logger("ocr_service")

SUPPORTED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}
SUPPORTED_PDF_EXT    = {".pdf"}


class OCRService:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")

    # ── Image OCR via Gemini Vision ───────────────────────────────
    def extract_text_from_image(self, image_bytes: bytes,
                                 mime_type: str = "image/jpeg") -> dict:
        """
        Sends image to Gemini Vision and extracts all text content.
        Returns {text, confidence, method, entities_hint}
        """
        if not self.api_key:
            return self._mock_ocr("No API key available")

        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=self.api_key)

            # Convert bytes to base64 inline image part
            image_b64 = base64.b64encode(image_bytes).decode("utf-8")

            prompt = """You are a medical document OCR system.
Extract ALL text content from this insurance document image.
Return the raw text exactly as it appears, preserving:
- Patient name, age, gender
- Policy number, claim number
- Diagnosis, treatment details
- Hospital name, doctor name
- Dates (admission, discharge)
- Amount figures (itemized if present)
- Any stamps, signatures labels

Output ONLY the extracted text. Do not add commentary."""

            response = client.models.generate_content(
                model="gemini-2.0-flash",
                contents=[
                    types.Content(parts=[
                        types.Part(text=prompt),
                        types.Part(inline_data=types.Blob(
                            mime_type=mime_type,
                            data=image_b64
                        ))
                    ])
                ]
            )
            extracted = response.text.strip() if response.text else ""
            logger.info(f"Gemini Vision OCR: extracted {len(extracted)} chars")
            return {
                "text":        extracted,
                "confidence":  0.92,
                "method":      "gemini_vision",
                "char_count":  len(extracted)
            }

        except Exception as e:
            logger.error(f"Gemini Vision OCR failed: {e}")
            return self._mock_ocr(str(e))

    # ── PDF Text Extraction ───────────────────────────────────────
    def extract_text_from_pdf(self, file_path: str) -> dict:
        """Extracts text from PDF using pypdf."""
        try:
            import pypdf
            reader = pypdf.PdfReader(file_path)
            text = ""
            for page in reader.pages:
                t = page.extract_text()
                if t:
                    text += t + "\n"
            text = text.strip()
            logger.info(f"PDF OCR: extracted {len(text)} chars from {len(reader.pages)} pages")
            return {
                "text":       text,
                "confidence": 0.95,
                "method":     "pypdf",
                "pages":      len(reader.pages),
                "char_count": len(text)
            }
        except ImportError:
            return self._mock_ocr("pypdf not installed")
        except Exception as e:
            logger.error(f"PDF extraction failed: {e}")
            return self._mock_ocr(str(e))

    # ── Unified Entry Point ───────────────────────────────────────
    def extract(self, filename: str, file_bytes: bytes,
                content_type: str = "") -> dict:
        """
        Routes to the correct extraction method based on file extension.
        Returns unified {text, confidence, method, char_count}
        """
        ext = ("." + filename.rsplit(".", 1)[-1]).lower() if "." in filename else ""

        if ext in SUPPORTED_PDF_EXT:
            # Write temp file for pypdf
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                tmp.write(file_bytes)
                tmp_path = tmp.name
            result = self.extract_text_from_pdf(tmp_path)
            os.unlink(tmp_path)
            return result

        elif ext in SUPPORTED_IMAGE_EXTS:
            mime = content_type if content_type and "/" in content_type else self._mime_for_ext(ext)
            return self.extract_text_from_image(file_bytes, mime_type=mime)

        else:
            return self._mock_ocr(f"Unsupported file type: {ext}")

    # ── Helpers ───────────────────────────────────────────────────
    def _mime_for_ext(self, ext: str) -> str:
        return {
            ".jpg":  "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png":  "image/png",
            ".webp": "image/webp",
            ".bmp":  "image/bmp",
            ".gif":  "image/gif",
        }.get(ext, "image/jpeg")

    def _mock_ocr(self, reason: str = "") -> dict:
        logger.warning(f"OCR fallback (mock): {reason}")
        return {
            "text":       "Mock OCR: Patient Name visible. Amount: 125000 INR. Diagnosis: Dengue Fever.",
            "confidence": 0.0,
            "method":     "mock_fallback",
            "char_count": 0,
            "reason":     reason
        }
