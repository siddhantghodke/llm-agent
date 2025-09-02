from langgraph.graph import StateGraph, END, START  # ✅ CORRECTED IMPORT
from state import WorkflowState
from tools import GoogleTools
import config
import time

tools = GoogleTools(config.CREDS_PATH, config.SHEET_ID, config.DOC_ID)

def fetch_pending_users_node(state: WorkflowState) -> WorkflowState:
    """Node 1: Fetch users pending approval"""
    print("🔍 Fetching pending users...")
    
    rows = tools.get_sheet_data()
    if not rows:
        return {**state, "pending_users": []}
    
    headers = rows[0]  # ['Name', 'Address', 'is_approved', 'sent_to_A', 'sent_to_me', 'is_rejected', 'is_deleted']
    data_rows = rows[1:]
    pending = []
    
    for i, row in enumerate(data_rows, start=2):  # Row 2 is first data row
        # Ensure row has enough columns
        while len(row) < len(headers):
            row.append('')
        
        # Map to your actual schema
        name = row[0] if len(row) > 0 else ''          # Column A: Name
        address = row[1] if len(row) > 1 else ''       # Column B: Address
        is_approved = row[2] if len(row) > 2 else ''   # Column C: is_approved
        sent_to_a = row[3] if len(row) > 3 else ''     # Column D: sent_to_A
        sent_to_me = row[4] if len(row) > 4 else ''    # Column E: sent_to_me
        is_rejected = row[5] if len(row) > 5 else ''   # Column F: is_rejected
        is_deleted = row[6] if len(row) > 6 else ''    # Column G: is_deleted
        
        # Check if user needs initial email to Anirudh
        # Skip if deleted or already sent to Anirudh
        print(f"DEBUG: Processing user {name}: sent_to_a={sent_to_a}, is_deleted={is_deleted}, is_approved={is_approved}")
        
        
        def is_false_value(val):
            return val in ['', '0', 'FALSE', 'False', 'false']
        
        def is_true_value(val):
            return val.upper() == 'TRUE' if isinstance(val, str) else str(val) == '1'
        
        
        if (is_false_value(is_deleted) and 
            is_false_value(sent_to_a) and 
            is_false_value(is_approved)):
            
            pending.append({
                'row_id': i,
                'name': name,
                'address': address,
                'is_approved': is_approved,
                'sent_to_a': sent_to_a,
                'sent_to_me': sent_to_me,
                'is_rejected': is_rejected,
                'is_deleted': is_deleted
            })
            print(f"DEBUG: Added {name} to pending users")
        else:
            print(f"DEBUG: Skipped {name} - deleted={is_deleted}, sent_to_a={sent_to_a}, approved={is_approved}")
    
    print(f"Found {len(pending)} pending users")
    return {**state, "pending_users": pending}

def send_email_to_anirudh_node(state: WorkflowState) -> WorkflowState:
    """Node 2: Send email to Anirudh for each pending user"""
    print("📧 Sending emails to Anirudh...")
    
    for user in state["pending_users"]:
        subject = f"Approval needed for user {user['name']}"
        body = f"""
        Hi Anirudh,
        
        Please review and approve the following user:
        
        Name: {user['name']}
        Address: {user['address']}
        
        Please update the Google Sheet 'is_approved' column with your decision (TRUE/FALSE).
        
        Thanks!
        """
        
        tools.send_email(config.ANIRUDH_EMAIL, subject, body)
        # Mark as sent to Anirudh (Column D: sent_to_A)
        tools.update_cell(user['row_id'], 'D', 'TRUE')
        print(f"✅ Email sent to Anirudh for {user['name']}")
    
    return state

def check_approvals_node(state: WorkflowState) -> WorkflowState:
    """Node 3: Check for approvals from Anirudh"""
    print("⏳ Checking for approvals...")
    
    completed = []
    still_pending = []
    
    # Get fresh data from sheet
    rows = tools.get_sheet_data()
    data_rows = rows[1:]
    
    for user in state["pending_users"]:
        row_index = user['row_id'] - 2  # Convert to 0-based index
        if row_index < len(data_rows):
            current_row = data_rows[row_index]
            is_approved = current_row[2] if len(current_row) > 2 else ''  # Column C
            
            print(f"DEBUG: Checking approval for {user['name']}: is_approved={is_approved}")
            
            # FIXED: Handle both TRUE/FALSE and 1/0 values
            if is_approved.upper() == 'TRUE' or str(is_approved) == '1':
                user['approval_status'] = 'APPROVED'
                completed.append(user)
                print(f"DEBUG: {user['name']} APPROVED")
            elif is_approved.upper() == 'FALSE' or str(is_approved) == '0':
                # Only mark as rejected if explicitly set to FALSE, not just 0 (which means not yet decided)
                if is_approved.upper() == 'FALSE':
                    user['approval_status'] = 'REJECTED'
                    completed.append(user)
                    print(f"DEBUG: {user['name']} REJECTED")
                else:
                    still_pending.append(user)
                    print(f"DEBUG: {user['name']} still pending (value: {is_approved})")
            else:
                still_pending.append(user)
                print(f"DEBUG: {user['name']} still pending (value: {is_approved})")
    
    print(f"✅ {len(completed)} users processed, {len(still_pending)} still pending")
    return {**state, "completed_users": completed, "pending_users": still_pending}

def send_email_to_manager_node(state: WorkflowState) -> WorkflowState:
    """Node 4: Send approved users to manager"""
    print("📬 Processing approved users...")
    
    approved_users = [u for u in state["completed_users"] if u['approval_status'] == 'APPROVED']
    
    for user in approved_users:
        subject = f"User approved: {user['name']}"
        body = f"""
        Hi Manager,
        
        The following user has been approved by Anirudh:
        
        Name: {user['name']}
        Address: {user['address']}
        
        Please proceed with onboarding.
        
        Best regards,
        Approval System
        """
        
        tools.send_email(config.MANAGER_EMAIL, subject, body)
        # Mark as sent to manager (Column E: sent_to_me)
        tools.update_cell(user['row_id'], 'E', 'TRUE')
        print(f"✅ Approved user {user['name']} sent to manager")
    
    return state

def update_google_docs_node(state: WorkflowState) -> WorkflowState:
    """Node 5: Update Google Docs with approval records"""
    print("📝 Updating Google Docs...")
    
    for user in state["completed_users"]:
        status_text = "APPROVED" if user['approval_status'] == 'APPROVED' else "REJECTED"
        doc_text = f"User: {user['name']} ({user['address']}) - Status: {status_text} - Date: {time.strftime('%Y-%m-%d %H:%M:%S')}"
        tools.append_to_doc(doc_text)
        
        # Mark rejected users in sheet (Column F: is_rejected)
        if user['approval_status'] == 'REJECTED':
            tools.update_cell(user['row_id'], 'F', 'TRUE')
    
    print("✅ Google Docs updated")
    return state

def should_continue(state: WorkflowState) -> str:
    """Conditional logic to determine next step"""
    if state["pending_users"]:
        # Still have pending users, wait and check again
        print(f"⏳ Waiting {config.POLL_INTERVAL} seconds before checking again...")
        time.sleep(config.POLL_INTERVAL)
        return "check_approvals"
    elif state["completed_users"]:
        return "process_completed"
    else:
        return END

def create_workflow():
    """Create and configure the LangGraph workflow"""
    # Create the workflow graph
    workflow = StateGraph(WorkflowState)

    # Add nodes
    workflow.add_node("fetch_users", fetch_pending_users_node)
    workflow.add_node("send_to_anirudh", send_email_to_anirudh_node)
    workflow.add_node("check_approvals", check_approvals_node)
    workflow.add_node("send_to_manager", send_email_to_manager_node)
    workflow.add_node("update_docs", update_google_docs_node)

    # Set entry point
    workflow.add_edge(START, "fetch_users")

    # Add edges
    workflow.add_edge("fetch_users", "send_to_anirudh")
    workflow.add_edge("send_to_anirudh", "check_approvals")
    workflow.add_conditional_edges(
        "check_approvals",
        should_continue,
        {
            "check_approvals": "check_approvals",
            "process_completed": "send_to_manager",
            END: END
        }
    )
    workflow.add_edge("send_to_manager", "update_docs")
    workflow.add_edge("update_docs", END)

    # Compile and return the workflow
    return workflow.compile()
