import os
from flask import Flask, request, jsonify

app = Flask(__name__)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy", "service": "cbk-fintech-gateway"}), 200


@app.route("/api/transfer-preview", methods=["GET", "POST"])
def transfer_preview():
    account = request.args.get("account") or (request.get_json(silent=True) or {}).get("account", "default")
    note = request.args.get("note") or (request.get_json(silent=True) or {}).get("note", "")
    return jsonify({
        "status": "preview_ok",
        "account": account,
        "note_echo": note,
        "kms_key_configured": bool(os.environ.get("KMS_KEY_ARN", "")),
    }), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)