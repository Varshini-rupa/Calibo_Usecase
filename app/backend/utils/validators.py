import re

ALLOWED_EXTENSIONS = {"pdf", "jpg", "png", "jpeg"}

def validate_file_extension(filename: str) -> bool:
    """Checks if the file has an allowed extension."""
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS

def sanitize_text(text: str) -> str:
    """Removes potentially dangerous script or HTML elements."""
    if not text:
        return ""
    # Strip HTML tags
    clean = re.sub(r"<[^>]*>", "", text)
    return clean.strip()
