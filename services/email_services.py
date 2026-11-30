import os
import smtplib
import ssl
from email.message import EmailMessage


def send_email(to, subject, body):
    """Send an email. If MAIL_USERNAME is not set, print it to the terminal instead (dev mode)."""
    username = os.getenv("MAIL_USERNAME")
    password = os.getenv("MAIL_PASSWORD")

    if not username or not password:
        print("\n----- EMAIL (dev mode, not actually sent) -----")
        print(f"To: {to}\nSubject: {subject}\n\n{body}")
        print("-----------------------------------------------\n")
        return

    msg = EmailMessage()
    msg["From"] = os.getenv("MAIL_FROM") or username
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)

    server = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    port = int(os.getenv("MAIL_PORT", "587"))
    with smtplib.SMTP(server, port, timeout=15) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(username, password)
        smtp.send_message(msg)


def send_reset_email(to, link):
    send_email(
        to,
        "Reset your password",
        "We received a request to reset your password.\n\n"
        f"Click this link to choose a new password (valid for 30 minutes):\n{link}\n\n"
        "If you didn't request this, you can ignore this email.",
    )


def send_otp_email(to, code):
    # Stand-in for SMS. To send a real text message, swap this for a provider like Twilio.
    send_email(
        to,
        "Your password reset code",
        f"Your 6-digit password reset code is: {code}\n\n"
        "It expires in 10 minutes. If you didn't request this, ignore this message.",
    )
