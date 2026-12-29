import os
import socket
from pathlib import Path
from flask import Flask, request, send_from_directory, render_template_string, redirect, url_for
from werkzeug.utils import secure_filename

app = Flask(__name__)

UPLOAD_DIR = Path(__file__).parent / "shared_files"
UPLOAD_DIR.mkdir(exist_ok=True)

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024 * 1024  # 5 GB limit

HTML_TEMPLATE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>LAN Share</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 720px; margin: 40px auto; padding: 0 16px; background: #0f172a; color: #e2e8f0; }
    .card { background: #1e293b; border-radius: 12px; padding: 20px; margin-bottom: 20px; }
    h1 { margin-top: 0; font-size: 1.5rem; }
    .ip { color: #38bdf8; font-weight: 600; }
    input[type=file] { margin: 12px 0; color: #cbd5e1; }
    button { background: #0284c7; color: white; border: none; padding: 10px 18px; border-radius: 8px; cursor: pointer; font-weight: 600; }
    button:hover { background: #0369a1; }
    ul { list-style: none; padding: 0; margin: 0; }
    li { display: flex; justify-content: space-between; align-items: center; padding: 10px 0; border-bottom: 1px solid #334155; }
    li:last-child { border-bottom: none; }
    a { color: #7dd3fc; text-decoration: none; }
    a:hover { text-decoration: underline; }
    .meta { color: #94a3b8; font-size: 0.85rem; }
  </style>
</head>
<body>
  <div class="card">
    <h1>LAN Share (LocalSend Style)</h1>
    <p class="meta">Connect other devices on the same Wi-Fi to: <span class="ip">http://{{ local_ip }}:5000</span></p>
    <form action="/upload" method="post" enctype="multipart/form-data">
      <input type="file" name="files" multiple required />
      <br />
      <button type="submit">Send Files</button>
    </form>
  </div>

  <div class="card">
    <h2>Shared Files ({{ files|length }})</h2>
    {% if files %}
      <ul>
        {% for f in files %}
          <li>
            <span>{{ f.name }} <span class="meta">({{ f.size_kb }} KB)</span></span>
            <a href="/download/{{ f.name }}">Download</a>
          </li>
        {% endfor %}
      </ul>
    {% else %}
      <p class="meta">No files shared yet.</p>
    {% endif %}
  </div>
</body>
</html>
"""

def get_local_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()

@app.route("/")
def index():
    items = []
    for p in sorted(UPLOAD_DIR.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
        if p.is_file():
            items.append({
                "name": p.name,
                "size_kb": round(p.stat().st_size / 1024, 1)
            })
    return render_template_string(HTML_TEMPLATE, files=items, local_ip=get_local_ip())

@app.route("/upload", methods=["POST"])
def upload():
    files = request.files.getlist("files")
    for f in files:
        if f and f.filename:
            safe_name = secure_filename(f.filename)
            if safe_name:
                f.save(UPLOAD_DIR / safe_name)
    return redirect(url_for("index"))

@app.route("/download/<path:filename>")
def download(filename):
    return send_from_directory(UPLOAD_DIR, filename, as_attachment=True)

if __name__ == "__main__":
    ip = get_local_ip()
    print(f"Running on http://{ip}:5000")
    app.run(host="0.0.0.0", port=5000, debug=False)
