import sib_api_v3_sdk
from sib_api_v3_sdk.rest import ApiException
from django.conf import settings

def send_password_creation_email(to_email, link):
    """Send a verification email with a unique link using Brevo API."""
    configuration = sib_api_v3_sdk.Configuration()
    configuration.api_key["api-key"] = settings.BREVO_API_KEY
    api_instance = sib_api_v3_sdk.TransactionalEmailsApi(
        sib_api_v3_sdk.ApiClient(configuration)
    )

    send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
        to=[{"email": to_email}],
        sender={"name": "Jadoo", "email": "victorokoth@jadoo.world"},
        subject="Set Your Password",
        html_content=f"<p>Click the link below to set your password:</p><p><a href='{link}'>Set Password</a></p>"
    )

    try:
        api_instance.send_transac_email(send_smtp_email)
    except ApiException as e:
        print("Error sending email:", e)


def send_login_confirmation_email(to_email, link):
    """Send login confirmation email using Brevo API."""
    configuration = sib_api_v3_sdk.Configuration()
    configuration.api_key["api-key"] = settings.BREVO_API_KEY
    api_instance = sib_api_v3_sdk.TransactionalEmailsApi(
        sib_api_v3_sdk.ApiClient(configuration)
    )

    send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
        to=[{"email": to_email}],
        sender={"name": "Jadoo", "email": "victorokoth@jadoo.world"},
        subject="Login Confirmation",
        html_content=f"""
            <p>Hello,</p>
            <p>Your account was successfully logged in.</p>
            <p>If this was not you, please change your password immediately.</p>
            <p><a href='{link}'>Go to Dashboard</a></p>
        """
    )

    try:
        api_instance.send_transac_email(send_smtp_email)
    except ApiException as e:
        print("Error sending email:", e)
