"""Transactional email delivery using the Resend HTTP API."""

import html
from fastapi import Depends
import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import UpstreamServiceError

RESEND_EMAILS_URL = "https://api.resend.com/emails"


class ResendEmailService:
    """Lightweight async Resend API client for verification and password reset emails."""

    def __init__(self, api_key: str, from_email: str) -> None:
        self.api_key = api_key.strip()
        self.from_email = from_email.strip() or "BizMate AI <onboarding@resend.dev>"

    @property
    def is_configured(self) -> bool:
        """Return True when RESEND_API_KEY is present."""
        return bool(self.api_key)

    def _build_branded_html(
        self,
        *,
        logo_url: str,
        heading: str,
        greeting: str,
        body_text: str,
        cta_label: str,
        cta_url: str,
        footer_note: str,
    ) -> str:
        escaped_logo = html.escape(logo_url, quote=True)
        escaped_heading = html.escape(heading)
        escaped_greeting = html.escape(greeting)
        escaped_body = html.escape(body_text)
        escaped_cta = html.escape(cta_label)
        escaped_url = html.escape(cta_url, quote=True)
        escaped_footer = html.escape(footer_note)

        return (
            "<div style=\"font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; "
            "max-width: 520px; margin: 0 auto; padding: 24px; color: #171717; background: #ffffff;\">"
            "<div style=\"margin-bottom: 20px; display: flex; align-items: center;\">"
            f"<img src=\"{escaped_logo}\" width=\"36\" height=\"36\" alt=\"BizMate AI\" "
            "style=\"border-radius: 8px; vertical-align: middle; display: inline-block;\" />"
            "<span style=\"font-weight: 600; font-size: 16px; margin-left: 10px; vertical-align: middle; color: #171717;\">"
            "BizMate AI</span>"
            "</div>"
            f"<h1 style=\"font-size: 20px; margin: 0 0 12px; color: #171717;\">{escaped_heading}</h1>"
            f"<p style=\"font-size: 14px; line-height: 1.6; color: #404040;\">{escaped_greeting}</p>"
            f"<p style=\"font-size: 14px; line-height: 1.6; color: #404040;\">{escaped_body}</p>"
            "<p style=\"margin: 24px 0;\">"
            f"<a href=\"{escaped_url}\" style=\"display: inline-block; background: #059669; color: #ffffff; "
            "text-decoration: none; font-weight: 600; font-size: 14px; padding: 12px 20px; border-radius: 8px;\">"
            f"{escaped_cta}</a></p>"
            "<p style=\"font-size: 12px; line-height: 1.5; color: #737373;\">"
            "If the button does not work, copy and paste this link into your browser:<br />"
            f"<a href=\"{escaped_url}\" style=\"color: #059669; word-break: break-all;\">{escaped_url}</a>"
            "</p>"
            f"<p style=\"font-size: 12px; line-height: 1.5; color: #737373; margin-top: 16px;\">{escaped_footer}</p>"
            "</div>"
        )

    async def _send_email(
        self,
        *,
        to_email: str,
        subject: str,
        html_body: str,
        text_body: str,
    ) -> None:
        if not self.is_configured:
            raise UpstreamServiceError(
                "RESEND_API_KEY is not configured. Set RESEND_API_KEY in backend/.env or enable DEBUG=true for local testing."
            )

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    RESEND_EMAILS_URL,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "from": self.from_email,
                        "to": [to_email],
                        "subject": subject,
                        "html": html_body,
                        "text": text_body,
                    },
                )
        except httpx.HTTPError as exc:
            raise UpstreamServiceError(f"Unable to reach Resend API: {exc}") from exc

        if response.status_code >= 400:
            message = response.text
            try:
                err_json = response.json()
                message = err_json.get("message") or err_json.get("error") or message
            except ValueError:
                pass
            raise UpstreamServiceError(f"Resend API error ({response.status_code}): {message}")

    async def send_verification_email(
        self,
        *,
        to_email: str,
        full_name: str,
        verify_url: str,
        logo_url: str = "",
    ) -> None:
        """Send an account verification link via Resend."""
        greeting = f"Hi {full_name.strip() or 'there'},"
        body_text = (
            "Welcome to BizMate AI. Click the button below to verify your email address "
            "and finish setting up your business."
        )
        html_body = self._build_branded_html(
            logo_url=logo_url,
            heading="Confirm your email address",
            greeting=greeting,
            body_text=body_text,
            cta_label="Verify Email Address",
            cta_url=verify_url,
            footer_note="If you did not create a BizMate AI account, you can safely ignore this email.",
        )
        text_body = (
            f"{greeting}\n\n"
            f"{body_text}\n\n"
            f"{verify_url}\n"
        )
        await self._send_email(
            to_email=to_email,
            subject="Verify your BizMate AI email address",
            html_body=html_body,
            text_body=text_body,
        )

    async def send_password_reset_email(
        self,
        *,
        to_email: str,
        full_name: str,
        reset_url: str,
        logo_url: str = "",
    ) -> None:
        """Send a password reset link via Resend."""
        greeting = f"Hi {full_name.strip() or 'there'},"
        body_text = (
            "We received a request to reset your BizMate AI password. "
            "Click the button below to choose a new password."
        )
        html_body = self._build_branded_html(
            logo_url=logo_url,
            heading="Reset your password",
            greeting=greeting,
            body_text=body_text,
            cta_label="Reset Password",
            cta_url=reset_url,
            footer_note="If you did not request a password reset, you can safely ignore this email.",
        )
        text_body = (
            f"{greeting}\n\n"
            f"{body_text}\n\n"
            f"{reset_url}\n"
        )
        await self._send_email(
            to_email=to_email,
            subject="Reset your BizMate AI password",
            html_body=html_body,
            text_body=text_body,
        )


def get_email_service(
    settings: Settings = Depends(get_settings),
) -> ResendEmailService:
    """FastAPI dependency returning a configured ResendEmailService."""
    return ResendEmailService(
        api_key=settings.resend_api_key,
        from_email=settings.resend_from_email,
    )
