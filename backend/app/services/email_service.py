import logging
from email.message import EmailMessage
import aiosmtplib
from app.config import settings

logger = logging.getLogger(__name__)


async def send_email(to: str, subject: str, body: str) -> bool:
    if not settings.SMTP_USER or not settings.SMTP_PASS:
        logger.warning(f"SMTP credentials missing. Would have sent email to {to} with subject '{subject}'")
        return False

    message = EmailMessage()
    message["From"] = f"{settings.STORE_NAME} <{settings.SMTP_USER}>"
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body, subtype="html")

    try:
        await aiosmtplib.send(
            message,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER,
            password=settings.SMTP_PASS,
            use_tls=settings.SMTP_PORT == 465,
            start_tls=settings.SMTP_PORT == 587,
        )
        return True
    except Exception as e:
        logger.error(f"Failed to send email to {to}: {str(e)}")
        return False


async def send_welcome_email(vendor_email: str, shop_name: str) -> bool:
    subject = f"Welcome to {settings.STORE_NAME}"
    body = f"""
    <html>
        <body>
            <h2>Welcome {shop_name}!</h2>
            <p>Thank you for registering as a vendor on {settings.STORE_NAME}.</p>
            <p>Your application is currently under review by our admin team. You will receive an email once it is approved.</p>
        </body>
    </html>
    """
    return await send_email(vendor_email, subject, body)


async def send_approval_email(vendor_email: str, shop_name: str) -> bool:
    subject = f"Your Vendor Account is Approved - {settings.STORE_NAME}"
    body = f"""
    <html>
        <body>
            <h2>Congratulations {shop_name}!</h2>
            <p>Your vendor account on {settings.STORE_NAME} has been approved.</p>
            <p>You can now log in and start managing your store.</p>
            <p><a href="{settings.PORTAL_URL}">Login to Vendor Portal</a></p>
        </body>
    </html>
    """
    return await send_email(vendor_email, subject, body)


async def send_rejection_email(vendor_email: str, shop_name: str, reason: str = "") -> bool:
    subject = f"Update on your Vendor Application - {settings.STORE_NAME}"
    reason_text = f"<p>Reason: {reason}</p>" if reason else ""
    body = f"""
    <html>
        <body>
            <h2>Hello {shop_name},</h2>
            <p>We regret to inform you that your vendor application on {settings.STORE_NAME} has been rejected.</p>
            {reason_text}
            <p>If you have any questions, please contact our support team.</p>
        </body>
    </html>
    """
    return await send_email(vendor_email, subject, body)


async def send_password_reset_email(email: str, token: str, reset_url: str) -> bool:
    subject = f"Password Reset - {settings.STORE_NAME}"
    body = f"""
    <html>
        <body>
            <h2>Password Reset Request</h2>
            <p>You requested to reset your password. Click the link below to set a new password:</p>
            <p><a href="{reset_url}?token={token}">Reset Password</a></p>
            <p>If you did not request this, please ignore this email. This link will expire in 1 hour.</p>
        </body>
    </html>
    """
    return await send_email(email, subject, body)


async def send_order_notification_email(vendor_email: str, order_number: str, total: float) -> bool:
    subject = f"New Order Received: {order_number} - {settings.STORE_NAME}"
    body = f"""
    <html>
        <body>
            <h2>You have a new order!</h2>
            <p>Order Number: {order_number}</p>
            <p>Order Total: Rs. {total}</p>
            <p>Please log in to your vendor portal to fulfill the order.</p>
            <p><a href="{settings.PORTAL_URL}">Login to Vendor Portal</a></p>
        </body>
    </html>
    """
    return await send_email(vendor_email, subject, body)
