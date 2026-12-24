import smtplib
from email.message import EmailMessage

from flask import current_app


def send_password_reset_email(recipient, reset_url):
    """Send through SMTP when configured; local development stays dependency-free."""
    if not current_app.config["MAIL_HOST"] or not current_app.config["MAIL_FROM"]:
        current_app.logger.info("Password reset requested for %s; SMTP is not configured.", recipient)
        return False

    message = EmailMessage()
    message["Subject"] = "Reset your EduMind password"
    message["From"] = current_app.config["MAIL_FROM"]
    message["To"] = recipient
    message.set_content(
        "We received a request to reset your EduMind password.\n\n"
        f"Reset your password: {reset_url}\n\n"
        "This link expires in one hour. If you did not request it, you can ignore this email."
    )
    with smtplib.SMTP(current_app.config["MAIL_HOST"], current_app.config["MAIL_PORT"], timeout=10) as server:
        if current_app.config["MAIL_USE_TLS"]:
            server.starttls()
        if current_app.config["MAIL_USERNAME"]:
            server.login(current_app.config["MAIL_USERNAME"], current_app.config["MAIL_PASSWORD"])
        server.send_message(message)
    return True
