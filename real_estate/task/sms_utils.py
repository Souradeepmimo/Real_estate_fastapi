
from real_estate.celery_app import celery_app
from twilio.rest import Client
import os
from dotenv import load_dotenv
import os

load_dotenv()


TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")

# Initialize Twilio client
client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

@celery_app.task
def send_sms(to_number: str, message: str):
    try:
        sent_message = client.messages.create(
            body=message,
            from_=TWILIO_PHONE_NUMBER,
            to=to_number
        )
        print(f"SMS sent successfully. SID: {sent_message.sid}")
    except Exception as e:
        print(f"Failed to send SMS: {e}")
