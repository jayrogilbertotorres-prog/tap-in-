"""SMTP delivery adapter. Configure privately; never log login links."""
import os
import ssl
import smtplib
from email.message import EmailMessage
from urllib.parse import urlsplit, urlencode

def send_login_link(recipient, token):
    origin = os.environ["TAPIN_PUBLIC_ORIGIN"].rstrip("/")
    parsed = urlsplit(origin)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment:
        raise ValueError("An HTTPS origin is required")
    # Fragment keeps token out of initial HTTP request logs.
    link = origin + "/account#" + urlencode({"token": token})
    msg = EmailMessage()
    msg["Subject"] = "Your TapIn sign-in link"
    msg["From"] = os.environ["TAPIN_SMTP_FROM"]
    msg["To"] = recipient
    msg.set_content("Sign in to TapIn using this private link:\n" + link + "\n\nExpires in 15 minutes. If you did not request this, ignore this email.")
    context = ssl.create_default_context()
    with smtplib.SMTP_SSL(os.environ["TAPIN_SMTP_HOST"], int(os.getenv("TAPIN_SMTP_PORT", "465")), timeout=15, context=context) as smtp:
        smtp.login(os.environ["TAPIN_SMTP_USER"], os.environ["TAPIN_SMTP_PASSWORD"])
        smtp.send_message(msg)
