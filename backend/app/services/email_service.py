import html
import smtplib
from email.message import EmailMessage
from typing import Optional

import httpx

from app.core.config import is_placeholder_value, settings
from app.core.exceptions import EmailConfigurationError, EmailDeliveryError
from app.core.logging import logger
from app.core.security import mask_email


class EmailService:
    """Production email provider integration for transactional verification emails."""

    def validate_configuration(self) -> None:
        if is_placeholder_value(settings.EMAIL_FROM_ADDRESS):
            raise EmailConfigurationError(
                "EMAIL_FROM_ADDRESS is not configured. Email delivery cannot proceed."
            )

        if settings.EMAIL_PROVIDER in ("resend", "brevo"):
            if is_placeholder_value(settings.EMAIL_API_KEY):
                raise EmailConfigurationError(
                    f"EMAIL_API_KEY is not configured for provider '{settings.EMAIL_PROVIDER}'."
                )
        elif settings.EMAIL_PROVIDER == "smtp":
            if is_placeholder_value(settings.SMTP_HOST):
                raise EmailConfigurationError("SMTP_HOST is not configured for provider 'smtp'.")
        else:
            raise EmailConfigurationError(
                f"Unsupported EMAIL_PROVIDER '{settings.EMAIL_PROVIDER}'."
            )

    @staticmethod
    def build_verification_otp_email(
        *,
        full_name: str,
        otp_code: str,
        expires_minutes: int,
    ) -> tuple[str, str, str]:
        cleaned_name = (full_name or "").strip() or "there"
        escaped_name = html.escape(cleaned_name)
        escaped_code = html.escape(otp_code)
        subject = "Verify your CouponMart email address"

        text_body = (
            f"Hi {cleaned_name},\n\n"
            "Welcome to CouponMart! Use the verification code below to confirm "
            "your email address:\n\n"
            f"Verification code: {otp_code}\n\n"
            f"This code expires in {expires_minutes} minutes and can only be used once.\n\n"
            "Security notice: Never share this verification code with anyone. "
            "CouponMart support will never ask you for this code.\n\n"
            "If you did not create a CouponMart account, you can safely ignore this email.\n\n"
            "— The CouponMart Team\n"
        )

        font_stack = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
        mono_stack = "'SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"
        html_body = (
            f'<!DOCTYPE html>\n<html lang="en">\n<head>\n'
            f'  <meta charset="UTF-8" />\n'
            f'  <meta name="viewport" content="width=device-width, initial-scale=1.0" />\n'
            f"  <title>{subject}</title>\n</head>\n"
            f'<body style="margin:0;padding:0;background-color:#fffcf8;'
            f'font-family:{font_stack};color:#32190f;">\n'
            f'  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" '
            f'style="background-color:#fffcf8;padding:32px 16px;">\n'
            f'    <tr>\n      <td align="center">\n'
            f'        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" '
            f'style="max-width:560px;background-color:#ffffff;'
            f'border:1px solid #f1e5d8;border-radius:20px;overflow:hidden;">\n'
            f"          <tr>\n"
            f'            <td style="padding:28px 32px 16px 32px;'
            f'border-bottom:1px solid #f1e5d8;background-color:#fff7ed;">\n'
            f'              <span style="display:inline-block;font-size:22px;font-weight:800;'
            f'letter-spacing:-0.02em;color:#32190f;">\n'
            f'                Coupon<span style="color:#e77a00;">Mart</span>\n'
            f"              </span>\n"
            f"            </td>\n"
            f"          </tr>\n"
            f"          <tr>\n"
            f'            <td style="padding:32px;">\n'
            f'              <h1 style="margin:0 0 12px 0;font-size:22px;'
            f'line-height:1.3;color:#32190f;">\n'
            f"                Confirm your email address\n"
            f"              </h1>\n"
            f'              <p style="margin:0 0 20px 0;font-size:15px;'
            f'line-height:1.6;color:#7c6c62;">\n'
            f"                Hi {escaped_name}, thanks for signing up for CouponMart. "
            f"Enter the 6-digit verification code below to activate your account:\n"
            f"              </p>\n"
            f'              <div style="margin:24px 0;padding:20px;background-color:#fff7ed;'
            f'border:1px solid #fed7aa;border-radius:14px;text-align:center;">\n'
            f'                <span style="display:inline-block;font-family:{mono_stack};'
            f'font-size:32px;font-weight:800;letter-spacing:10px;color:#32190f;">\n'
            f"                  {escaped_code}\n"
            f"                </span>\n"
            f"              </div>\n"
            f'              <p style="margin:0 0 16px 0;font-size:14px;'
            f'line-height:1.6;color:#7c6c62;">\n'
            f"                This code expires in "
            f'<strong style="color:#32190f;">{expires_minutes} minutes</strong> '
            f"and can only be used once.\n"
            f"              </p>\n"
            f'              <div style="margin:20px 0 0 0;padding:14px 16px;'
            f'background-color:#fff1f0;border:1px solid #ffccc7;border-radius:12px;">\n'
            f'                <p style="margin:0;font-size:13px;'
            f'line-height:1.5;color:#cf1322;">\n'
            f"                  <strong>Security warning:</strong> Never share this code with "
            f"anyone. CouponMart staff will never ask for your verification code.\n"
            f"                </p>\n"
            f"              </div>\n"
            f"            </td>\n"
            f"          </tr>\n"
            f"          <tr>\n"
            f'            <td style="padding:18px 32px;border-top:1px solid #f1e5d8;'
            f'background-color:#fffcf8;font-size:12px;line-height:1.5;color:#88796f;">\n'
            f"              If you did not request this email, you can safely ignore it.\n"
            f"            </td>\n"
            f"          </tr>\n"
            f"        </table>\n"
            f"      </td>\n"
            f"    </tr>\n"
            f"  </table>\n"
            f"</body>\n</html>"
        )
        return subject, html_body, text_body

    def send_verification_otp(
        self,
        *,
        recipient_email: str,
        full_name: str,
        otp_code: str,
        expires_minutes: Optional[int] = None,
    ) -> str:
        self.validate_configuration()
        ttl_minutes = expires_minutes or settings.OTP_EXPIRY_MINUTES
        subject, html_body, text_body = self.build_verification_otp_email(
            full_name=full_name,
            otp_code=otp_code,
            expires_minutes=ttl_minutes,
        )

        provider = settings.EMAIL_PROVIDER
        if provider == "resend":
            return self._send_via_resend(recipient_email, subject, html_body, text_body)
        if provider == "brevo":
            return self._send_via_brevo(recipient_email, full_name, subject, html_body, text_body)
        if provider == "smtp":
            return self._send_via_smtp(recipient_email, subject, html_body, text_body)
        raise EmailConfigurationError(f"Unsupported EMAIL_PROVIDER '{provider}'.")

    def _send_via_resend(
        self,
        recipient_email: str,
        subject: str,
        html_body: str,
        text_body: str,
    ) -> str:
        from_header = f"{settings.EMAIL_FROM_NAME} <{settings.EMAIL_FROM_ADDRESS}>"
        try:
            with httpx.Client(timeout=settings.EMAIL_TIMEOUT_SECONDS) as client:
                response = client.post(
                    "https://api.resend.com/emails",
                    headers={
                        "Authorization": f"Bearer {settings.EMAIL_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "from": from_header,
                        "to": [recipient_email],
                        "subject": subject,
                        "html": html_body,
                        "text": text_body,
                    },
                )
        except httpx.TimeoutException as exc:
            logger.error("Resend timeout delivering OTP to %s", mask_email(recipient_email))
            raise EmailDeliveryError(
                "Verification email provider timed out. Please try again."
            ) from exc
        except httpx.RequestError as exc:
            logger.error(
                "Resend network error delivering OTP to %s: %s",
                mask_email(recipient_email),
                type(exc).__name__,
            )
            raise EmailDeliveryError(
                "Could not reach the email delivery service. Please try again."
            ) from exc

        if response.status_code not in (200, 201, 202):
            logger.error(
                "Resend rejected OTP email for %s with status=%s",
                mask_email(recipient_email),
                response.status_code,
            )
            raise EmailDeliveryError(
                "Verification email could not be delivered right now. Please try again."
            )

        data = response.json() if response.content else {}
        message_id = str(data.get("id") or "resend-accepted")
        logger.info(
            "OTP email accepted by Resend for %s id=%s",
            mask_email(recipient_email),
            message_id,
        )
        return message_id

    def _send_via_brevo(
        self,
        recipient_email: str,
        full_name: str,
        subject: str,
        html_body: str,
        text_body: str,
    ) -> str:
        try:
            with httpx.Client(timeout=settings.EMAIL_TIMEOUT_SECONDS) as client:
                response = client.post(
                    "https://api.brevo.com/v3/smtp/email",
                    headers={
                        "api-key": settings.EMAIL_API_KEY or "",
                        "Content-Type": "application/json",
                        "Accept": "application/json",
                    },
                    json={
                        "sender": {
                            "name": settings.EMAIL_FROM_NAME,
                            "email": settings.EMAIL_FROM_ADDRESS,
                        },
                        "to": [{"email": recipient_email, "name": full_name}],
                        "subject": subject,
                        "htmlContent": html_body,
                        "textContent": text_body,
                    },
                )
        except httpx.TimeoutException as exc:
            logger.error("Brevo timeout delivering OTP to %s", mask_email(recipient_email))
            raise EmailDeliveryError(
                "Verification email provider timed out. Please try again."
            ) from exc
        except httpx.RequestError as exc:
            logger.error(
                "Brevo network error delivering OTP to %s: %s",
                mask_email(recipient_email),
                type(exc).__name__,
            )
            raise EmailDeliveryError(
                "Could not reach the email delivery service. Please try again."
            ) from exc

        if response.status_code not in (200, 201, 202):
            logger.error(
                "Brevo rejected OTP email for %s with status=%s",
                mask_email(recipient_email),
                response.status_code,
            )
            raise EmailDeliveryError(
                "Verification email could not be delivered right now. Please try again."
            )

        data = response.json() if response.content else {}
        message_id = str(data.get("messageId") or "brevo-accepted")
        logger.info(
            "OTP email accepted by Brevo for %s id=%s",
            mask_email(recipient_email),
            message_id,
        )
        return message_id

    def _send_via_smtp(
        self,
        recipient_email: str,
        subject: str,
        html_body: str,
        text_body: str,
    ) -> str:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = f"{settings.EMAIL_FROM_NAME} <{settings.EMAIL_FROM_ADDRESS}>"
        msg["To"] = recipient_email
        msg.set_content(text_body)
        msg.add_alternative(html_body, subtype="html")

        try:
            with smtplib.SMTP(
                settings.SMTP_HOST or "",
                settings.SMTP_PORT,
                timeout=settings.EMAIL_TIMEOUT_SECONDS,
            ) as server:
                if settings.SMTP_USE_TLS:
                    server.starttls()
                if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
                    server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.send_message(msg)
        except (TimeoutError, smtplib.SMTPException, OSError) as exc:
            logger.error(
                "SMTP delivery failed for %s: %s",
                mask_email(recipient_email),
                type(exc).__name__,
            )
            raise EmailDeliveryError(
                "Verification email could not be delivered right now. Please try again."
            ) from exc

        logger.info("OTP email accepted by SMTP for %s", mask_email(recipient_email))
        return "smtp-accepted"


email_service = EmailService()
