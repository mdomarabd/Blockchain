from config import get_fernet

def encrypt_grade(value: str) -> str:
    return get_fernet().encrypt(str(value).encode()).decode()

def decrypt_grade(value: str) -> str:
    return get_fernet().decrypt(value.encode()).decode()

def visible_transactions(chain, actor: dict):
    """Return only records the logged-in role is authorized to consult."""
    role = actor["role"]
    student_id = actor.get("student_id")
    output = []
    for block in chain:
        for tx in block.get("transactions", []):
            if tx.get("type") != "GRADE_PUBLISHED":
                continue
            if role == "teacher":
                # Teacher may consult grades they published.
                if tx.get("teacher_id") == "teacher":
                    output.append({**tx, "grade": decrypt_grade(tx["grade_ciphertext"])})
            elif role == "registrar":
                output.append({**tx, "grade": decrypt_grade(tx["grade_ciphertext"])})
            elif role == "student" and tx.get("student_id") == student_id:
                output.append({**tx, "grade": decrypt_grade(tx["grade_ciphertext"])})
            elif role == "dean":
                # Dean gets publication metadata, never the grade value or ciphertext.
                output.append({
                    "type": tx.get("type"),
                    "student_id": tx.get("student_id"),
                    "course": tx.get("course"),
                    "teacher_id": tx.get("teacher_id"),
                    "published_at": tx.get("published_at"),
                    "block_index": block.get("index"),
                })
    return output
