from pathlib import Path
from uuid import uuid4

from werkzeug.utils import secure_filename


ALLOWED_DOCUMENTS = {".pdf", ".docx", ".txt"}
ALLOWED_MEDIA = {".mp4", ".webm", ".mp3", ".wav", ".pdf"}
ALLOWED_VIDEOS = {".mp4", ".mov", ".webm"}
VIDEO_MIME_TYPES = {".mp4": {"video/mp4", "application/mp4"}, ".mov": {"video/quicktime"}, ".webm": {"video/webm"}}


def video_type(upload):
    """Validate extension, declared MIME, and a container signature."""
    filename = secure_filename(upload.filename or "")
    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_VIDEOS:
        raise ValueError("Unsupported video format. Use MP4, MOV, or WebM.")
    declared = (upload.mimetype or "").lower()
    if declared and declared not in VIDEO_MIME_TYPES[extension]:
        raise ValueError("The video MIME type does not match its file extension.")
    header = upload.stream.read(4096)
    upload.stream.seek(0)
    if extension == ".webm" and not (header.startswith(b"\x1a\x45\xdf\xa3") and b"webm" in header.lower()):
        raise ValueError("The selected WebM file is not a valid WebM container.")
    if extension in {".mp4", ".mov"} and not (len(header) >= 12 and header[4:8] == b"ftyp"):
        raise ValueError("The selected video is not a valid MP4/MOV container.")
    if extension == ".mov" and b"qt  " not in header[:64]:
        raise ValueError("The selected MOV file has an invalid QuickTime container.")
    return filename, extension, declared or next(iter(VIDEO_MIME_TYPES[extension]))


def stream_size_limited(stream, target, max_bytes):
    total = 0
    while True:
        chunk = stream.read(1024 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise ValueError("Videos must be 200 MiB (209715200 bytes) or smaller.")
        target.write(chunk)
    return total


class LimitedStream:
    """File-object wrapper used by boto3 multipart uploads without buffering a video."""
    def __init__(self, stream, max_bytes):
        self.stream, self.max_bytes, self.total = stream, max_bytes, 0

    def read(self, size=-1):
        chunk = self.stream.read(size)
        self.total += len(chunk)
        if self.total > self.max_bytes:
            raise ValueError("Videos must be 200 MiB (209715200 bytes) or smaller.")
        return chunk

    def seekable(self): return False


class VideoStorage:
    def __init__(self, config): self.config, self.provider = config, config.get("STORAGE_PROVIDER", "local").lower()
    def _s3(self):
        if not all((self.config.get("S3_BUCKET"), self.config.get("S3_ACCESS_KEY_ID"), self.config.get("S3_SECRET_ACCESS_KEY"))):
            raise RuntimeError("S3 storage is selected but S3_BUCKET, S3_ACCESS_KEY_ID, and S3_SECRET_ACCESS_KEY are required.")
        import boto3
        return boto3.client("s3", endpoint_url=self.config.get("S3_ENDPOINT_URL") or None, region_name=self.config.get("S3_REGION"), aws_access_key_id=self.config.get("S3_ACCESS_KEY_ID"), aws_secret_access_key=self.config.get("S3_SECRET_ACCESS_KEY"))
    def save_video(self, upload, user_id):
        filename, extension, mime_type = video_type(upload); key = f"videos/{user_id}/{uuid4().hex}{extension}"; maximum = self.config["MAX_VIDEO_BYTES"]
        if self.provider == "s3":
            limited = LimitedStream(upload.stream, maximum); self._s3().upload_fileobj(limited, self.config["S3_BUCKET"], key, ExtraArgs={"ContentType": mime_type}); size = limited.total
        elif self.provider == "local":
            target = Path(self.config["UPLOAD_FOLDER"]) / key; target.parent.mkdir(parents=True, exist_ok=True)
            try:
                with target.open("wb") as destination: size = stream_size_limited(upload.stream, destination, maximum)
            except Exception:
                target.unlink(missing_ok=True); raise
        else: raise RuntimeError("STORAGE_PROVIDER must be local or s3.")
        return key, filename, mime_type, size
    def open_or_url(self, key):
        if self.provider == "s3": return self._s3().generate_presigned_url("get_object", Params={"Bucket": self.config["S3_BUCKET"], "Key": key}, ExpiresIn=300), None
        return None, Path(self.config["UPLOAD_FOLDER"]) / key
    def delete(self, key):
        if self.provider == "s3":
            self._s3().delete_object(Bucket=self.config["S3_BUCKET"], Key=key)
        elif self.provider == "local":
            (Path(self.config["UPLOAD_FOLDER"]) / key).unlink(missing_ok=True)
        else:
            raise RuntimeError("STORAGE_PROVIDER must be local or s3.")


def delete_document_upload(storage_url, root):
    """Remove a locally stored document without allowing paths outside uploads/documents."""
    if not storage_url:
        return
    prefix = "/uploads/documents/"
    if not storage_url.startswith(prefix):
        raise RuntimeError("Document storage location is invalid.")
    filename = storage_url.removeprefix(prefix)
    if not filename or Path(filename).name != filename:
        raise RuntimeError("Document storage location is invalid.")
    (Path(root) / "documents" / filename).unlink(missing_ok=True)


def save_upload(upload, root, category, allowed_extensions):
    filename = secure_filename(upload.filename or "upload")
    extension = Path(filename).suffix.lower()
    if extension not in allowed_extensions:
        raise ValueError(f"Unsupported file type. Allowed: {', '.join(sorted(allowed_extensions))}.")
    target_dir = Path(root) / category
    target_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid4().hex}{extension}"
    upload.save(target_dir / stored_name)
    return f"/uploads/{category}/{stored_name}", filename, extension.lstrip(".")
