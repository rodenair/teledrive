import os
import tempfile

from flask import Flask, after_this_request, redirect, render_template, request, send_file, url_for
from werkzeug.utils import secure_filename

from . import service

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2_000_000_000  # matches local Bot API's per-request cap


def _human_size(num_bytes):
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.0f}{unit}" if unit == "B" else f"{size:.1f}{unit}"
        size /= 1024


@app.route("/")
def index():
    rows = service.list_files()
    files = [
        {
            "filename": filename,
            "size_display": _human_size(size),
            "mime_type": mime_type,
            "created_at": created_at,
        }
        for filename, size, mime_type, created_at in rows
    ]
    return render_template("index.html", files=files)


@app.route("/upload", methods=["POST"])
def upload():
    uploaded = request.files.get("file")
    if not uploaded or not uploaded.filename:
        return redirect(url_for("index"))

    safe_name = secure_filename(uploaded.filename)
    tmp_dir = tempfile.mkdtemp(prefix="teledrive-up-")
    tmp_path = os.path.join(tmp_dir, safe_name)
    uploaded.save(tmp_path)
    try:
        service.upload_file(tmp_path)
    finally:
        os.remove(tmp_path)
        os.rmdir(tmp_dir)

    return redirect(url_for("index"))


@app.route("/download/<path:filename>")
def download(filename):
    safe_name = secure_filename(filename)
    tmp_path = os.path.join(tempfile.gettempdir(), f"teledrive-dl-{safe_name}")
    service.download_file(filename, tmp_path)

    @after_this_request
    def cleanup(response):
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        return response

    return send_file(tmp_path, as_attachment=True, download_name=filename)


@app.route("/sw.js")
def service_worker():
    # served at root so its default scope covers the whole app, not just /static/
    return app.send_static_file("sw.js")


def main():
    app.run(host="0.0.0.0", port=int(os.environ.get("TELEDRIVE_WEB_PORT", 8000)))


if __name__ == "__main__":
    main()
