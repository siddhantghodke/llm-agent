from google.oauth2 import service_account
from googleapiclient.discovery import build
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import config

class GoogleTools:
    def __init__(self, creds_path, sheet_id, doc_id):
        self.sheet_id = sheet_id
        self.doc_id = doc_id
        
        # Initialize credentials for different services (removed Gmail API)
        sheets_scopes = ['https://www.googleapis.com/auth/spreadsheets']
        docs_scopes = ['https://www.googleapis.com/auth/documents']
        
        sheets_creds = service_account.Credentials.from_service_account_file(creds_path, scopes=sheets_scopes)
        docs_creds = service_account.Credentials.from_service_account_file(creds_path, scopes=docs_scopes)
        
        self.sheets_service = build('sheets', 'v4', credentials=sheets_creds)
        self.docs_service = build('docs', 'v1', credentials=docs_creds)

    def get_sheet_data(self):
        try:
            print(f"DEBUG: Accessing sheet ID: {self.sheet_id}")
            result = self.sheets_service.spreadsheets().values().get(
                spreadsheetId=self.sheet_id, range="Sheet1"
            ).execute()
            values = result.get('values', [])
            print(f"DEBUG: Retrieved {len(values)} rows from sheet")
            if values:
                print(f"DEBUG: Headers: {values[0]}")
                if len(values) > 1:
                    print(f"DEBUG: First data row: {values[1]}")
            else:
                print("DEBUG: No data returned from sheet!")
            return values
        except Exception as e:
            print(f"ERROR accessing Google Sheets: {e}")
            return []

    def update_cell(self, row_index, col_letter, value):
        range_str = f"Sheet1!{col_letter}{row_index}"
        body = {'values': [[value]]}
        self.sheets_service.spreadsheets().values().update(
            spreadsheetId=self.sheet_id, 
            range=range_str, 
            valueInputOption="RAW", 
            body=body
        ).execute()

    def send_email(self, to, subject, body):
        """Send email using SMTP instead of Gmail API"""
        
        smtp_server = "smtp.gmail.com"
        port = 587
        
        message = MIMEMultipart()
        message["From"] = config.SMTP_EMAIL
        message["To"] = to
        message["Subject"] = subject
        message.attach(MIMEText(body, "plain"))
        
        try:
            print(f"📧 Sending email to {to}...")
            server = smtplib.SMTP(smtp_server, port)
            server.starttls()
            server.login(config.SMTP_EMAIL, config.SMTP_PASSWORD)
            text = message.as_string()
            server.sendmail(config.SMTP_EMAIL, to, text)
            server.quit()
            print(f"✅ Email sent successfully to {to}")
        except Exception as e:
            print(f"❌ Error sending email to {to}: {e}")

    def append_to_doc(self, text):
        requests = [{
            'insertText': {
                'location': {'index': 1},
                'text': text + '\n'
            }
        }]
        self.docs_service.documents().batchUpdate(
            documentId=self.doc_id, 
            body={'requests': requests}
        ).execute()
