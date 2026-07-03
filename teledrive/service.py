import hashlib
import json
import mimetypes
import os

from . import config, db, telegram_client


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def upload_file(path):
    if not os.path.isfile(path):
        raise FileNotFoundError(path)

    checksum = _sha256(path)
    size = os.path.getsize(path)
    file_ids = []

    with open(path, "rb") as f:
        while chunk := f.read(config.CHUNK_SIZE):
            file_ids.append(telegram_client.send_document(chunk))

    with db.connect() as conn:
        conn.execute(
            "INSERT INTO files (filename, size, mime_type, checksum, chunks) VALUES (?, ?, ?, ?, ?)",
            (
                os.path.basename(path),
                size,
                mimetypes.guess_type(path)[0],
                checksum,
                json.dumps(file_ids),
            ),
        )

    return checksum


def download_file(filename, dest_path):
    with db.connect() as conn:
        row = conn.execute(
            "SELECT chunks, checksum FROM files WHERE filename = ? ORDER BY id DESC LIMIT 1",
            (filename,),
        ).fetchone()

    if row is None:
        raise FileNotFoundError(f"no file named {filename!r} in the index")

    chunks, checksum = json.loads(row[0]), row[1]

    with open(dest_path, "wb") as out:
        for file_id in chunks:
            file_path = telegram_client.get_file_path(file_id)
            with open(file_path, "rb") as part:
                out.write(part.read())

    if _sha256(dest_path) != checksum:
        raise ValueError("checksum mismatch after download")


def list_files():
    with db.connect() as conn:
        return conn.execute(
            "SELECT filename, size, mime_type, created_at FROM files ORDER BY created_at DESC"
        ).fetchall()
