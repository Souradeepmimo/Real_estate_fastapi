
from real_estate.celery_app import celery_app
import yagmail
from dotenv import load_dotenv
import os

load_dotenv()


GMAIL_USER = os.getenv("GMAIL_USER")
APP_PASSWORD = os.getenv("APP_PASSWORD")

yag = yagmail.SMTP(GMAIL_USER, APP_PASSWORD)

@celery_app.task
def send_email(receiver,subject,content):
    try:
        yag.send(
            to=receiver,
            subject=subject,
            contents=content
        )

        print(f"Email sent to {receiver}")

    except Exception as e:
        print(f"Error sending email: {e}")
