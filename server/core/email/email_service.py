from typing import List
from urllib.parse import quote

from fastapi import UploadFile
from fastapi_mail import MessageSchema
from loguru import logger

from server.config import SettingsEmailService, settings
from server.core.email.adapters.aws_ses_adapter import SESEmailAdapter
from server.core.email.adapters.google_adapter import GoogleEmailAdapter
from server.core.email.adapters.sendgrid_adapter import SendGridEmailAdapter
from server.core.email.template_utils import render_template
from server.user.models.user import User


class EmailService:
    settings = SettingsEmailService()

    def _get_adapter(self):
        provider = self.settings.EMAIL_PROVIDER
        if provider == "google":
            return GoogleEmailAdapter(self.settings)
        elif provider == "sendgrid":
            return SendGridEmailAdapter(self.settings)
        elif provider == "ses":
            return SESEmailAdapter(self.settings)
        else:
            raise ValueError(f"Unknown email provider: {provider}")

    async def _send_email(
        self,
        subject: str,
        to_address: list,
        body_text: str = "",
        html: str = "",
        template_body: dict = "",
        template_name: str = "",
        attachments: List[UploadFile] = [],
    ):
        """
        Helper method to send an email
        :param to_address: Destination email address
        :param subject: Subject link for email
        :param body_text: Email body as text, must be utf-8 encoded
        :param template_body: Dictionary with the necessary data for html
        :param template_name: String template name html
        :param attachments: List with file(s) or path(s)
        :param is_service: Bool determines whether the service message
        """
        # Check if any email contains example.com domain
        for email in to_address:
            if "@example.com" in email.lower():
                logger.info(f"Skipping email send to {email} (example.com domain)")
                return
        
        try:
            adapter = self._get_adapter()
            message = await self._create_body_message(
                subject, to_address, body_text, html, template_body, attachments
            )

            await adapter.send_email(message)
        except Exception as ex:
            logger.error(f"Sending Email to {to_address} caused exception: {ex}.")
            return
        logger.info(f"Sending Email to {to_address} was successful!")

    @staticmethod
    async def _create_body_message(
        subject: str,
        to_address: list,
        body_text: str = "",
        html: str = "",
        template_body: dict = "",
        attachments: List[UploadFile] = [],
    ):
        """
        Depending on the type of sending (with or without template)
        the message body is formed
        """
        if template_body:
            return MessageSchema(
                subject=subject,
                recipients=to_address,
                template_body=template_body,
                subtype="html",
                attachments=attachments,
            )
        elif html:
            return MessageSchema(
                subject=subject,
                recipients=to_address,
                body=html,
                subtype="html",
                attachments=attachments,
            )
        else:
            return MessageSchema(
                subject=subject,
                recipients=to_address,
                body=body_text,
                attachments=attachments,
                subtype="plain",
            )

    @staticmethod
    def email_closing():
        return "\n\nBest regards"

    async def send_opt_code(self, user: User):
        submit_url = f"{settings.FE_SUBMIT_OTP_PAGE}?otp_code={user.otp_code}"
        
        context = {
            "first_name": user.first_name,
            "last_name": user.last_name,
            "otp_code": user.otp_code,
            "submit_url": submit_url,
            "project_name": settings.PROJECT_NAME
        }
        
        body_text, html = render_template("account_activation", context)
        
        return await self._send_email(
            to_address=[user.email],
            subject=f"{settings.PROJECT_NAME}: Account Activation",
            body_text=body_text,
            html=html,
        )

    async def send_recovery_code(self, user: User):
        url = f"{settings.FE_CHECK_RECOVERY_CODE_PAGE}?recovery_code={user.recovery_code}&email={quote(user.email)}"
        
        context = {
            "first_name": user.first_name,
            "last_name": user.last_name,
            "recovery_code": user.recovery_code,
            "url": url,
            "project_name": settings.PROJECT_NAME
        }
        
        body_text, html = render_template("password_recovery", context)
        
        return await self._send_email(
            to_address=[user.email],
            subject=f"{settings.PROJECT_NAME}: Password Recovery",
            body_text=body_text,
            html=html,
        )

    async def send_change_data_opt_code(self, user: User):
        context = {
            "first_name": user.first_name,
            "last_name": user.last_name,
            "change_data_opt_code": user.change_data_opt_code,
            "project_name": settings.PROJECT_NAME
        }
        
        body_text, html = render_template("account_update", context)
        
        return await self._send_email(
            to_address=[user.email],
            subject=f"{settings.PROJECT_NAME}: Account Update",
            body_text=body_text,
            html=html,
        )

    async def send_mentor_request_accepted(self, student: User, mentor: User):
        """Send email notification to student when mentor request is accepted"""
        platform_link = f"{settings.FE_BASE}dashboard"
        
        context = {
            "student_first_name": student.first_name,
            "student_last_name": student.last_name,
            "mentor_first_name": mentor.first_name,
            "mentor_last_name": mentor.last_name,
            "platform_link": platform_link,
            "project_name": settings.PROJECT_NAME
        }
        
        body_text, html = render_template("mentor_request_accepted", context)
        
        return await self._send_email(
            to_address=[student.email],
            subject=f"{settings.PROJECT_NAME}: Your mentorship request was accepted!",
            body_text=body_text,
            html=html
        )

    async def send_mentor_unavailable(self, student: User, mentor: User):
        """Send email notification to student when mentor becomes unavailable"""
        platform_link = f"{settings.FE_BASE}dashboard"
        
        context = {
            "student_first_name": student.first_name,
            "student_last_name": student.last_name,
            "mentor_first_name": mentor.first_name,
            "mentor_last_name": mentor.last_name,
            "platform_link": platform_link,
            "project_name": settings.PROJECT_NAME
        }
        
        body_text, html = render_template("mentor_unavailable", context)
        
        return await self._send_email(
            to_address=[student.email],
            subject=f"{settings.PROJECT_NAME}: Your mentor is no longer available",
            body_text=body_text,
            html=html
        )

    async def send_student_unavailable(self, mentor: User, student: User):
        """Send email notification to mentor when student becomes unavailable"""
        platform_link = f"{settings.FE_BASE}mentoring/dashboard"
        
        context = {
            "first_name": mentor.first_name,
            "student_first_name": student.first_name,
            "student_last_name": student.last_name,
            "platform_link": platform_link,
            "project_name": settings.PROJECT_NAME
        }
        
        body_text, html = render_template("student_unavailable", context)
        
        return await self._send_email(
            to_address=[mentor.email],
            subject=f"{settings.PROJECT_NAME}: One of your students is no longer available",
            body_text=body_text,
            html=html
        )

    async def send_mentoring_request_approved(self, user: User):
        """Send email notification to user when mentoring request is approved"""
        platform_link = f"{settings.FE_BASE}mentoring/dashboard"
        
        context = {
            "first_name": user.first_name,
            "last_name": user.last_name,
            "platform_link": platform_link,
            "project_name": settings.PROJECT_NAME
        }
        
        body_text, html = render_template("mentoring_request_approved", context)
        
        return await self._send_email(
            to_address=[user.email],
            subject=f"{settings.PROJECT_NAME}: Your mentor request has been approved!",
            body_text=body_text,
            html=html
        )

    async def send_mentoring_request_rejected(self, user: User, admin_notes: str = None):
        """Send email notification to user when mentoring request is rejected"""
        platform_link = f"{settings.FE_BASE}dashboard"
        
        context = {
            "first_name": user.first_name,
            "last_name": user.last_name,
            "platform_link": platform_link,
            "admin_notes": admin_notes,
            "project_name": settings.PROJECT_NAME
        }
        
        body_text, html = render_template("mentoring_request_rejected", context)
        
        return await self._send_email(
            to_address=[user.email],
            subject=f"{settings.PROJECT_NAME}: Your mentor application was rejected",
            body_text=body_text,
            html=html
        )

    async def send_mentorship_ended_email(self, student_email: str, student_name: str, mentor_name: str):
        """Send email notification to student when mentorship is ended by mentor"""
        platform_link = f"{settings.FE_BASE}dashboard"
        
        context = {
            "student_name": student_name,
            "mentor_name": mentor_name,
            "platform_link": platform_link,
            "project_name": settings.PROJECT_NAME
        }
        
        body_text, html = render_template("mentorship_ended", context)
        
        return await self._send_email(
            to_address=[student_email],
            subject=f"{settings.PROJECT_NAME}: Your mentorship has ended",
            body_text=body_text,
            html=html
        )

    async def send_email_change_confirmation(self, user: User, new_email: str, otp_code: str):
        """Send email confirmation for email change"""
        submit_url = f"{settings.FE_BASE}submit_email_update?code={otp_code}"
        
        context = {
            "first_name": user.first_name,
            "last_name": user.last_name,
            "submit_url": submit_url,
            "project_name": settings.PROJECT_NAME
        }
        
        body_text, html = render_template("email_change_confirmation", context)
        
        return await self._send_email(
            to_address=[new_email],
            subject=f"{settings.PROJECT_NAME}: Confirm your new email address",
            body_text=body_text,
            html=html
        )

