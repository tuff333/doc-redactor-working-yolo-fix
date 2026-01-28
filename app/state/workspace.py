"""
Workspace state management.

This module tracks which documents are open, active pages, and
temporary artifacts. For now it's a simple in-memory structure.
In a multi-user or production system, you'd persist this per user.
"""

from typing import Dict, Optional

# Simple in-memory workspace
_workspace_state: Dict[str, dict] = {}


def open_document(doc_id: int):
    """
    Mark a document as open in the workspace.
    """
    key = str(doc_id)
    if key not in _workspace_state:
        _workspace_state[key] = {
            "active_page": 1,
            "selections": [],
        }


def set_active_page(doc_id: int, page: int):
    """
    Set the active page for a document.
    """
    key = str(doc_id)
    if key in _workspace_state:
        _workspace_state[key]["active_page"] = page


def get_state(doc_id: int) -> Optional[dict]:
    """
    Get workspace state for a document.
    """
    return _workspace_state.get(str(doc_id))


def close_document(doc_id: int):
    """
    Remove a document from workspace tracking.
    """
    _workspace_state.pop(str(doc_id), None)
