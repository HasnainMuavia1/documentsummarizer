import os
import uuid
from typing import Optional
from flask import Flask, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename

from script import summarize_text, answer_question_over_text


UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
STATIC_FOLDER = os.path.join(os.path.dirname(__file__), "static")
ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}


app = Flask(__name__, static_folder=STATIC_FOLDER)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(STATIC_FOLDER, exist_ok=True)


# Simple in-memory store: session_id -> document text
SESSION_TEXT_CACHE = {}


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def extract_text_from_file(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".txt":
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    if ext == ".pdf":
        try:
            import pdfplumber  # type: ignore
        except Exception as e:
            raise RuntimeError("pdfplumber is required to extract PDF text. Please install it.") from e
        text_parts = []
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                text_parts.append(page.extract_text() or "")
        return "\n".join(text_parts)
    if ext == ".docx":
        try:
            import docx  # type: ignore
        except Exception as e:
            raise RuntimeError("python-docx is required to extract DOCX text. Please install it.") from e
        doc = docx.Document(path)
        return "\n".join(p.text for p in doc.paragraphs)
    raise ValueError("Unsupported file type")


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        file.save(save_path)
        try:
            text = extract_text_from_file(save_path)
        except Exception as e:
            return jsonify({"error": str(e)}), 500
        session_id = str(uuid.uuid4())
        SESSION_TEXT_CACHE[session_id] = text
        return jsonify({"session_id": session_id, "chars": len(text)})
    return jsonify({"error": "File type not allowed"}), 400


@app.route("/api/summarize", methods=["POST"])
def api_summarize():
    data = request.get_json(silent=True) or {}
    session_id: Optional[str] = data.get("session_id")
    max_words: int = int(data.get("max_words", 160))
    if not session_id or session_id not in SESSION_TEXT_CACHE:
        return jsonify({"error": "Invalid or missing session_id"}), 400
    doc_text = SESSION_TEXT_CACHE[session_id]
    try:
        summary = summarize_text(doc_text, max_words=max_words)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    return jsonify({"summary": summary})


@app.route("/api/ask", methods=["POST"])
def api_ask():
    data = request.get_json(silent=True) or {}
    session_id: Optional[str] = data.get("session_id")
    question: Optional[str] = data.get("question")
    if not session_id or session_id not in SESSION_TEXT_CACHE:
        return jsonify({"error": "Invalid or missing session_id"}), 400
    if not question:
        return jsonify({"error": "Missing question"}), 400
    doc_text = SESSION_TEXT_CACHE[session_id]
    try:
        answer = answer_question_over_text(doc_text, question)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    return jsonify({"answer": answer})


@app.route("/static/<path:path>")
def send_static(path):
    return send_from_directory(app.static_folder, path)


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "1") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)


