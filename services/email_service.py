import smtplib
from email.mime.text import MIMEText
from config import EMAIL_CONFIG, APP_BASE_URL


def send_verification_email(to_email, token):
    verify_link = f"{APP_BASE_URL}/verify-email?token={token}"

    body = f"""
Welcome!

Please verify your email by clicking the link below:

{verify_link}

If you did not create this account, please ignore this email.
"""

    msg = MIMEText(body)
    msg["Subject"] = "Verify your email"
    msg["From"] = EMAIL_CONFIG["EMAIL"]
    msg["To"] = to_email

    server = smtplib.SMTP(
        EMAIL_CONFIG["SMTP_SERVER"],
        EMAIL_CONFIG["SMTP_PORT"]
    )
    server.starttls()
    server.login(
        EMAIL_CONFIG["EMAIL"],
        EMAIL_CONFIG["PASSWORD"]
    )
    server.send_message(msg)
    server.quit()


print("email_service loaded")
