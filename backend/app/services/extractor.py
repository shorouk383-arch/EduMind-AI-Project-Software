from io import BytesIO
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from docx import Document as WordDocument
from pypdf import PdfReader
from werkzeug.utils import secure_filename

from app.services.text_engine import normalize


COMPARE_EXTENSIONS = {".pdf", ".doc", ".docx", ".txt"}
COMPARE_MIME_TYPES = {
    ".pdf": {"application/pdf"},
    ".doc": {"application/msword", "application/octet-stream"},
    ".docx": {"application/vnd.openxmlformats-officedocument.wordprocessingml.document", "application/octet-stream"},
    ".txt": {"text/plain", "application/octet-stream"},
}


def extract_legacy_doc(data):
    """Extract a legacy Word document without persisting the original upload."""
    antiword = shutil.which("antiword")
    if antiword:
        with tempfile.NamedTemporaryFile(suffix=".doc") as source:
            source.write(data); source.flush()
            completed = subprocess.run([antiword, source.name], capture_output=True, check=False, timeout=20)
        if completed.returncode:
            raise ValueError("The Word document could not be read. It may be corrupted or password-protected.")
        return normalize(completed.stdout.decode("utf-8", errors="replace"))
    if sys.platform.startswith("win"):
        try:
            import win32com.client
            with tempfile.TemporaryDirectory() as directory:
                source = Path(directory) / "upload.doc"; source.write_bytes(data)
                word = win32com.client.DispatchEx("Word.Application"); word.Visible = False
                try:
                    document = word.Documents.Open(str(source), ReadOnly=True)
                    try: return normalize(document.Content.Text)
                    finally: document.Close(False)
                finally: word.Quit()
        except Exception as error:
            raise ValueError("The DOC file could not be read. It may be corrupted, password-protected, or require Microsoft Word on this server.") from error
    raise ValueError("Legacy .doc extraction requires antiword on this server. Please save the file as .docx and upload it again.")


def extract_bytes(data, filename):
    suffix = Path(filename or "").suffix.lower()
    if suffix == ".txt":
        for encoding in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
            try:
                return normalize(data.decode(encoding))
            except UnicodeDecodeError:
                pass
        raise ValueError("The TXT file cannot be decoded.")
    if suffix == ".pdf":
        reader = PdfReader(BytesIO(data))
        return normalize(" ".join(page.extract_text() or "" for page in reader.pages))
    if suffix == ".docx":
        try:
            document = WordDocument(BytesIO(data))
        except Exception as error:
            raise ValueError("The DOCX file could not be read. It may be corrupted or password-protected.") from error
        return normalize(" ".join(item.text for item in document.paragraphs if item.text.strip()))
    if suffix == ".doc":
        return extract_legacy_doc(data)
    raise ValueError("Upload a PDF, DOC, DOCX, or TXT document.")


def extract_upload(upload, max_bytes=None):
    filename = secure_filename(upload.filename or "")
    suffix = Path(filename).suffix.lower()
    if not filename or suffix not in COMPARE_EXTENSIONS:
        raise ValueError("Unsupported file type. Upload a PDF, DOC, DOCX, or TXT document.")
    declared_mime = (upload.mimetype or "").lower()
    if declared_mime and declared_mime not in COMPARE_MIME_TYPES[suffix]:
        raise ValueError("The file type does not match its extension.")
    data = upload.read((max_bytes or 10 * 1024 * 1024) + 1)
    if not data:
        raise ValueError("The uploaded file is empty.")
    if max_bytes and len(data) > max_bytes:
        raise ValueError(f"Documents must be {max_bytes // (1024 * 1024)} MiB or smaller.")
    if suffix == ".pdf" and not data.startswith(b"%PDF"):
        raise ValueError("The selected PDF file is invalid or corrupted.")
    if suffix == ".docx" and not data.startswith(b"PK"):
        raise ValueError("The selected DOCX file is invalid or corrupted.")
    if suffix == ".doc" and not data.startswith(b"\xd0\xcf\x11\xe0"):
        raise ValueError("The selected DOC file is invalid or corrupted.")
    try:
        text = extract_bytes(data, filename)
    except ValueError:
        raise
    except Exception as error:
        raise ValueError("The document could not be read. It may be corrupted or password-protected.") from error
    if not text.strip():
        if suffix == ".pdf":
            raise ValueError("No selectable text was found in this PDF. Scanned PDFs require OCR, which is not enabled.")
        raise ValueError("No text was found in this document.")
    return text, filename
