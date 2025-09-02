# Configuration constants
import os
from dotenv import load_dotenv
load_dotenv()

CREDS_PATH = os.getenv('CREDS_PATH')
SHEET_ID = os.getenv('SHEET_ID')
DOC_ID = os.getenv('DOC_ID')
ANIRUDH_EMAIL = os.getenv('ANIRUDH_EMAIL')
MANAGER_EMAIL = os.getenv('MANAGER_EMAIL')
POLL_INTERVAL = os.getenv('POLL_INTERVAL') # seconds

SMTP_EMAIL =  os.getenv('SMTP_EMAIL')    # Your Gmail address
SMTP_PASSWORD = os.getenv('SMTP_PASSWORD')