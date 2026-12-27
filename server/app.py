import os

from flask import Flask, jsonify, request

from .algorithm import compare_all, verdict
from .loader import tokens_for

MAX_DOCUMENTS = 200
MAX_CHARS = 400_000


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024

    def sizes(mode):
        return (4, 3) if mode == "code" else (3, 3)

    @app.get("/health")
    def health():
        return jsonify({"ok": True, "service": "muqarin", "version": "1.0.0"})

    @app.post("/compare")
    def compare_endpoint():
        payload = request.get_json(silent=True) or {}
        documents = payload.get("documents")
        if not isinstance(documents, list) or len(documents) < 2:
            return jsonify({"error": "send at least two documents"}), 400
        if len(documents) > MAX_DOCUMENTS:
            return jsonify({"error": "too many documents, limit is %d" % MAX_DOCUMENTS}), 400

        mode = payload.get("mode", "text")
        if mode not in ("text", "code"):
            return jsonify({"error": "mode must be text or code"}), 400

        prepared = []
        for position, document in enumerate(documents):
            if not isinstance(document, dict):
                return jsonify({"error": "document %d is not an object" % position}), 400
            text = str(document.get("text", ""))
            if len(text) > MAX_CHARS:
                return jsonify({"error": "document %d is too large" % position}), 400
            tokens = tokens_for(text, mode)
            if not tokens:
                continue
            prepared.append({"name": str(document.get("name") or "document-%d" % (position + 1)), "tokens": tokens})

        if len(prepared) < 2:
            return jsonify({"error": "need at least two non-empty documents"}), 400

        size, window = sizes(mode)
        pairs = compare_all(prepared, size=size, window=window)
        flagged = [pair for pair in pairs if pair["containment"] >= 0.15]
        return jsonify(
            {
                "mode": mode,
                "documents": len(prepared),
                "pairs": len(pairs),
                "flagged": len(flagged),
                "results": pairs,
            }
        )

    @app.post("/compare-files")
    def compare_files():
        mode = request.form.get("mode", "text")
        if mode not in ("text", "code"):
            return jsonify({"error": "mode must be text or code"}), 400
        uploads = request.files.getlist("files")
        if len(uploads) < 2:
            return jsonify({"error": "upload at least two files"}), 400
        prepared = []
        for upload in uploads[:MAX_DOCUMENTS]:
            text = upload.read().decode("utf-8", errors="replace")
            tokens = tokens_for(text, mode)
            if tokens:
                prepared.append({"name": upload.filename or "file", "tokens": tokens})
        if len(prepared) < 2:
            return jsonify({"error": "need at least two non-empty files"}), 400
        size, window = sizes(mode)
        pairs = compare_all(prepared, size=size, window=window)
        return jsonify({"mode": mode, "documents": len(prepared), "results": pairs})

    @app.errorhandler(413)
    def too_large(_):
        return jsonify({"error": "upload is larger than 32 MB"}), 413

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8100")), debug=False)
