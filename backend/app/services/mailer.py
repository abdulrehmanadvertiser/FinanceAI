"""Sends the 6-digit login code by email (plain SMTP: Gmail with an app password, Brevo, Mailgun, ...)."""
import smtplib
from email.message import EmailMessage

from fastapi import HTTPException

from .. import config


def send_login_code(email: str, code: str) -> None:
    if config.PRINT_LOGIN_CODES and not config.SMTP_HOST:
        print(f"[FinanceAI] login code for {email}: {code}", flush=True)     # testing only
        return
    if not config.SMTP_HOST:
        raise HTTPException(503, "Email is not set up on the server yet. Please try again later.")
    msg = EmailMessage()
    msg["Subject"] = f"Your FinanceAI login code: {code}"
    msg["From"] = config.SMTP_FROM
    msg["To"] = email
    msg.set_content(
        f"Your FinanceAI login code is {code}.\n\n"
        f"It is valid for 10 minutes. If you did not ask for it, you can ignore this email."
    )
    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=20) as smtp:
            smtp.starttls()
            if config.SMTP_USER:
                smtp.login(config.SMTP_USER, config.SMTP_PASSWORD)
            smtp.send_message(msg)
    except (smtplib.SMTPException, OSError):
        raise HTTPException(503, "The login code could not be emailed. Please try again in a minute.")
