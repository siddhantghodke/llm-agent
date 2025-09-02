from graph import create_workflow
import config

def main():
    """Main entry point for the approval workflow"""
    print("🚀 Starting LangGraph Approval Workflow...")
    
    # Create the workflow
    app = create_workflow()
    
    # Initial state
    initial_state = {
        "pending_users": [],
        "current_user": None,
        "approval_status": None,
        "completed_users": [],
        "failed_users": []
    }
    
    # Run the workflow
    result = app.invoke(initial_state)
    
    print("🎉 Workflow completed!")
    print(f"Processed {len(result['completed_users'])} users")

if __name__ == "__main__":
    main()
