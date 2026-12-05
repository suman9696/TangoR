"""Fail-closed adapter. Implement only from Tango's official API contract.
Do not scrape pages, extract session cookies, collect passwords/OTPs, or reuse
browser extension tokens. Creator-authorized API access does not itself imply
permission to capture other creators' live media."""
import os
def provider_status():
    if os.getenv("TANGO_API_BASE") and os.getenv("TANGO_API_CLIENT_ID"):
        return "credentials present; endpoints still need verified implementation"
    return "NOT CONFIGURED — recording jobs remain pending"
def login_url():
    return os.getenv("TANGO_OAUTH_AUTHORIZE_URL")
