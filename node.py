import argparse
import hmac
import os
import time
import requests
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from blockchain import Blockchain
from config import NODES, CHAIN_DIR, get_api_token
from permissions import visible_transactions, encrypt_grade

app = Flask(__name__)
NODE_NAME = None
NODE_URLS = None
chain = None

def peers():
    return [url for name, url in NODE_URLS.items() if name != NODE_NAME]

@app.errorhandler(Exception)
def handle_unexpected_error(exc):
    if isinstance(exc, HTTPException):
        return jsonify({"error": exc.description}), exc.code
    return jsonify({"error": f"{type(exc).__name__}: {exc}"}), 500

@app.before_request
def protect_api():
    # Health is intentionally public so Railway health checks can reach it.
    if request.endpoint == "health":
        return None
    try:
        expected = get_api_token()
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 503
    supplied = request.headers.get("X-API-TOKEN", "")
    if not hmac.compare_digest(supplied, expected):
        return jsonify({"error": "Unauthorized"}), 401
    return None

@app.get("/health")
def health():
    return jsonify({"status": "ok", "node": NODE_NAME, "height": len(chain.chain) - 1})

@app.get("/chain")
def get_chain():
    return jsonify({"chain": chain.chain, "length": len(chain.chain)})

@app.get("/grades")
def get_grades():
    actor = request.args.get("actor", "")
    allowed = {
        "teacher": {"role": "teacher"},
        "student1": {"role": "student", "student_id": "S001"},
        "student2": {"role": "student", "student_id": "S002"},
        "registrar": {"role": "registrar"},
        "dean": {"role": "dean"},
    }
    if actor not in allowed:
        return jsonify({"error": "Unknown actor"}), 400
    return jsonify({"grades": visible_transactions(chain.chain, allowed[actor])})

@app.post("/publish")
def publish():
    data = request.get_json(silent=True) or {}
    if NODE_NAME != "teacher":
        return jsonify({"error": "Only the teacher node can publish grades."}), 403

    student_id = str(data.get("student_id", "")).strip()
    course = str(data.get("course", "")).strip()
    grade = data.get("grade")
    if student_id not in {"S001", "S002"} or not course:
        return jsonify({"error": "Select a valid student and course."}), 400
    try:
        grade_num = float(grade)
    except (TypeError, ValueError):
        return jsonify({"error": "Grade must be numeric."}), 400
    if not 0 <= grade_num <= 20:
        return jsonify({"error": "Grade must be between 0 and 20."}), 400

    for block in chain.chain:
        for tx in block.get("transactions", []):
            if (tx.get("type") == "GRADE_PUBLISHED"
                and tx.get("student_id") == student_id
                and tx.get("course", "").lower() == course.lower()):
                return jsonify({"error": "A grade for this student/course already exists and cannot be replaced."}), 409

    tx = {
        "type": "GRADE_PUBLISHED",
        "student_id": student_id,
        "course": course,
        "grade_ciphertext": encrypt_grade(f"{grade_num:g}"),
        "teacher_id": "teacher",
        "published_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
    }
    block = chain.mine_block([tx])

    # Immediately replicate the newly mined block to every peer node.
    # Each peer validates the complete chain before accepting it.
    replication = {}
    headers = {"X-API-TOKEN": get_api_token()}
    payload = {"chain": chain.chain}
    for peer_name, peer_url in NODE_URLS.items():
        if peer_name == NODE_NAME:
            continue
        try:
            peer_response = requests.post(
                peer_url + "/receive-chain",
                json=payload,
                headers=headers,
                timeout=12,
            )
            replication[peer_name] = {
                "accepted": peer_response.ok,
                "status_code": peer_response.status_code,
            }
        except requests.RequestException as exc:
            replication[peer_name] = {"accepted": False, "error": str(exc)}

    return jsonify({
        "message": "Grade mined on teacher node.",
        "block": block,
        "replication": replication,
        "note": "The grade value is encrypted in the shared ledger. Authorized dashboards decrypt only permitted records."
    }), 201

@app.post("/sync")
def sync():
    candidates = []
    errors = []
    headers = {"X-API-TOKEN": get_api_token()}
    for url in peers():
        try:
            r = requests.get(url + "/chain", headers=headers, timeout=8)
            r.raise_for_status()
            candidates.append(r.json()["chain"])
        except (requests.RequestException, ValueError) as exc:
            errors.append(f"{url}: {exc}")
    changed = chain.restore_from_peers(candidates)
    return jsonify({
        "updated": changed,
        "length": len(chain.chain),
        "valid": chain.is_valid_chain(chain.chain),
        "peer_errors": errors,
    })

@app.post("/receive-chain")
def receive_chain():
    data = request.get_json(silent=True) or {}
    candidate = data.get("chain")
    if not chain.is_valid_chain(candidate):
        return jsonify({"accepted": False, "reason": "Invalid chain"}), 400
    changed = chain.replace_chain(candidate)
    return jsonify({"accepted": True, "replaced": changed, "length": len(chain.chain)})

@app.post("/tamper")
def tamper():
    data = request.get_json(silent=True) or {}
    try:
        chain.tamper_for_demo(int(data.get("block_index", 1)))
        return jsonify({"message": "Demo tampering applied. Chain should now fail validation.",
                        "valid": chain.is_valid_chain(chain.chain)})
    except (ValueError, IndexError) as exc:
        return jsonify({"error": str(exc)}), 400

def create_app(node_name=None):
    global NODE_NAME, NODE_URLS, chain
    NODE_NAME = node_name or os.getenv("NODE_NAME", "teacher")
    if NODE_NAME not in NODES:
        raise RuntimeError(f"Unknown NODE_NAME: {NODE_NAME}")
    NODE_URLS = NODES
    os.makedirs(CHAIN_DIR, exist_ok=True)
    path = os.path.join(CHAIN_DIR, f"{NODE_NAME}_chain.json")
    chain = Blockchain(NODE_NAME, path)
    return app

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True, choices=list(NODES))
    args = parser.parse_args()
    create_app(args.name)
    port = int(os.getenv("PORT", 5001 + list(NODES).index(args.name)))
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False, threaded=True)
