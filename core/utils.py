# accounts/utils.py
from django.core.signing import TimestampSigner, BadSignature, SignatureExpired

signer = TimestampSigner()

def generate_token(email):
    return signer.sign(email)

def verify_token(token, max_age=3600):
    from django.core.signing import SignatureExpired
    try:
        email = signer.unsign(token, max_age=max_age)
        return email
    except (BadSignature, SignatureExpired):
        return None
