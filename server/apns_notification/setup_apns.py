import os

from pushjack import APNSClient


def get_apns_client():
    """Initialize and return an APNs client using settings from configuration."""
    return APNSClient(
        certificate=os.getenv("APNS_CERT_FILE"),
        default_error_timeout=10,
        default_expiration_offset=60 * 60 * 24 * 30,
    )
