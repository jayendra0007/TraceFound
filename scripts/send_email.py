import os
import resend
from dotenv import load_dotenv

# Load the .env file
load_dotenv()

# Set the API key
resend.api_key = os.environ["RESEND_API_KEY"]

# Send an email
params = {
    "from": "TraceFound <tracefoundofficial@gmail.com>",   # ← change this line only
    "to": ["tracefoundofficial@gmail.com"], # ← put your real Gmail here
    "subject": "Test Email from TraceFound",
    "html": "<h1>Hello!</h1><p>This is a test email from TraceFound.</p>",
}
response = resend.Emails.send(params)
print("Email sent! ID:", response["id"])