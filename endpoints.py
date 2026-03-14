from flask import Blueprint

from config import logger
from responses import success_response, error_response
from tempmail_client import get_client


bp = Blueprint("api", __name__)


@bp.route("/api/email", methods=["GET"])
def get_email():
    client = get_client()
    try:
        email = client.get_current_email()
        return success_response({"email": email})
    except Exception as exc:
        logger.exception("Failed to getting email")
        return error_response(str(exc), status=500)


@bp.route("/api/inbox", methods=["GET"])
def list_inbox():
    client = get_client()
    try:
        emails = client.list_emails()
        result = [
            {
                "id": email.id,
                "sender": email.sender,
                "subject": email.subject,
                "time": email.time,
            }
            for email in emails
        ]
        return success_response(result)
    except Exception as exc:
        logger.exception("Failed to receive list of mails")
        return error_response(str(exc), status=500)


@bp.route("/api/email/<email_id>", methods=["GET"])
def get_email_by_id(email_id: str):
    client = get_client()
    try:
        content = client.get_email_content(email_id)
        return success_response(content)
    except ValueError as exc:
        return error_response(str(exc), status=400)
    except Exception as exc:
        logger.exception("Failed to receive mails")
        return error_response(str(exc), status=500)


@bp.route("/api/email/refresh", methods=["POST"])
def refresh_email():
    client = get_client()
    try:
        new_email = client.refresh_email()
        return success_response({"email": new_email})
    except Exception as exc:
        logger.exception("Failed to update email")
        return error_response(str(exc), status=500)