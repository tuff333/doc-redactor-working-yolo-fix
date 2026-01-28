from .database import get_conn

def get_dashboard_stats():
    """
    Compute simple dashboard stats:
    - total documents
    - total redactions
    - total history entries
    """
    with get_conn() as conn:
        docs = conn.execute("SELECT COUNT(*) AS c FROM documents").fetchone()["c"]
        reds = conn.execute("SELECT COUNT(*) AS c FROM redactions").fetchone()["c"]
        hist = conn.execute("SELECT COUNT(*) AS c FROM history").fetchone()["c"]

    return {
        "total_documents": docs,
        "total_redactions": reds,
        "total_history": hist,
    }
