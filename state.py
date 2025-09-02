from typing import List, Dict, Optional
from typing_extensions import TypedDict

class WorkflowState(TypedDict):
    pending_users: List[Dict]  # Will contain: name, address, is_approved, sent_to_a, sent_to_me, is_rejected, is_deleted
    current_user: Optional[Dict]
    approval_status: Optional[str]
    completed_users: List[Dict]
    failed_users: List[Dict]
