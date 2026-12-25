"""Pictures and uploaded files, named by their own hash and kept in one folder per customer. A folder on this machine, or S3 with a local copy."""
from __future__ import annotations
import os, shutil, tempfile, threading, time
from pathlib import Path
from . import sha

from ..locks import PDF  # noqa: F401  kept here for older callers
TYPES = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".tif": "image/tiff", ".webp": "image/webp"}


class Blobs:
    def __init__(self, where: str, data_dir: Path, kms_key: str = "", client=None):
        self.root = Path(data_dir).resolve() / "blobs"; self.bucket = None
        if where != "dir":
            if not where.startswith("s3://"): raise SystemExit("MILAAN_BLOBS is 'dir' or 's3://bucket/prefix'.")
            self.bucket, _, self.prefix = where[5:].partition("/"); self.kms = kms_key
            if client is None:
                import boto3
                client = boto3.client("s3")
            self.s3 = client

    def _path(self, blob: str) -> Path:
        p = (self.root / blob).resolve()
        if not p.is_relative_to(self.root): raise ValueError("bad picture name")
        return p

    def put(self, customer: str, data: bytes, ext: str) -> str:
        blob = f"{customer}/{sha(data)}{ext}"; p = self._path(blob)
        if not p.exists():
            self._write(p, data)
        if self.bucket:   # always sent, so a file that was only half stored last time gets there
            extra = {"ServerSideEncryption": "aws:kms", "SSEKMSKeyId": self.kms} if self.kms else {}
            self.s3.put_object(Bucket=self.bucket, Key=self._key(blob), Body=data, ContentType=TYPES.get(ext, "application/octet-stream"), **extra)
        return blob

    def remove(self, blob: str) -> None:
        """For good, after nothing points at it any more."""
        self._path(blob).unlink(missing_ok=True)
        if self.bucket: self.s3.delete_object(Bucket=self.bucket, Key=self._key(blob))

    def work(self) -> tempfile.TemporaryDirectory:
        """A folder for one step. It lies with the papers, not in the shared folder of the machine, and a backup leaves it out."""
        d = self.root.parent / "cache" / "work"; d.mkdir(parents=True, exist_ok=True); return tempfile.TemporaryDirectory(prefix="step-", dir=d)

    def sweep(self, hours: float = 6) -> int:
        """Removes what a worker that was killed left in there."""
        old = [p for p in (self.root.parent / "cache" / "work").glob("step-*") if p.stat().st_mtime < time.time() - hours * 3600]
        for p in old: shutil.rmtree(p, ignore_errors=True)
        return len(old)

    def path(self, blob: str) -> Path:
        """A real file on this machine."""
        p = self._path(blob)
        if not p.exists():
            if not self.bucket: raise FileNotFoundError(blob)
            data = self.s3.get_object(Bucket=self.bucket, Key=self._key(blob))["Body"].read()
            if sha(data) != p.stem: raise ValueError("the stored picture is not the one that was saved")
            self._write(p, data)
        return p

    def _key(self, blob: str) -> str:
        return f"{self.prefix.strip('/')}/{blob}".lstrip("/")

    @staticmethod
    def _write(p: Path, data: bytes) -> None:
        p.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=p.parent)
        with os.fdopen(fd, "wb") as f: f.write(data)
        os.replace(tmp, p)   # a half-written file is never seen
