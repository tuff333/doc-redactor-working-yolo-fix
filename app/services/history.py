from datetime import datetime
from . import settings  # just to show cross-service usage is possible
from ..database import get_conn

def log_action(document_id, action: str, details: str = ""):
    """
    Log an action performed on a document (or global action if document_id is None).
    """
    ts = datetime.now().isoformat(timespec="seconds")
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO history(document_id, action, details, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (document_id, action, details, ts),
        )
        conn.commit()
