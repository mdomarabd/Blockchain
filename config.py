import json
import os
from pathlib import Path

from cryptography.fernet import Fernet
from dotenv import load_dotenv

load_dotenv()

ACTORS = {
    "teacher": {"role": "teacher", "node": "teacher"},
    "student1": {"role": "student", "student_id": "S001", "node": "student1"},
    "student2": {"role": "student", "student_id": "S002", "node": "student2"},
    "registrar": {"role": "registrar", "node": "registrar"},
    "dean": {"role": "dean", "node": "dean"},
}

DEFAULT_NODES = {
    "teacher": "http://127.0.0.1:5001",
    "student1": "http://127.0.0.1:5002",
    "student2": "http://127.0.0.1:5003",
    "registrar": "http://127.0.0.1:5004",
    "dean": "http://127.0.0.1:5005",
}

def load_node_urls():
    raw = os.getenv("NODE_URLS", "").strip()
    if not raw:
        return DEFAULT_NODES.copy()
    try:
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise ValueError("NODE_URLS must be a JSON object.")
        result = {}
        for name in DEFAULT_NODES:
            value = str(parsed.get(name, "")).strip().rstrip("/")
            if not value:
                raise ValueError(f"NODE_URLS is missing '{name}'.")
            result[name] = value
        return result
    except (json.JSONDecodeError, TypeError) as exc:
        raise RuntimeError("NODE_URLS must contain valid JSON mapping each node name to its URL.") from exc

NODES = load_node_urls()
DIFFICULTY = int(os.getenv("DIFFICULTY", "4"))
CHAIN_DIR = os.getenv("DATA_DIR", str(Path(__file__).resolve().parent / "data"))

def get_api_token():
    token = os.getenv("API_TOKEN", "").strip()
    if not token:
        raise RuntimeError("API_TOKEN is missing. Configure the same strong token on the Streamlit service and all node services.")
    return token

def get_api_headers():
    return {"X-API-TOKEN": get_api_token()}

def get_fernet():
    key = os.getenv("FERNET_KEY", "").strip()
    if not key or key == "REPLACE_WITH_GENERATED_FERNET_KEY":
        raise RuntimeError("FERNET_KEY is not configured. Generate one with: python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\"")
    return Fernet(key.encode())
