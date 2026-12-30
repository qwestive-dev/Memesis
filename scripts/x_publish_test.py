"""Publish one explicitly approved text-only test from the verified Mimbo account."""
import base64
import json
import os
import re
import tempfile
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request

try:
    from .x_authorize import AuthorizationError, fetch_json, ME_URL, TOKEN_URL
except ImportError:
    from x_authorize import AuthorizationError, fetch_json, ME_URL, TOKEN_URL

USERNAME = "mimboai"
POST_URL = "https://api.x.com/2/tweets"
HOME = Path.home() / ".memesis"


def validate_text(text):
    text = text.strip()
    if not 10 <= len(text) <= 240 or not text.isascii() or not text.isprintable():
        raise AuthorizationError("Use 10–240 printable ASCII characters.")
    if re.search(r"[@#$<>]|https?://|www\.|\b\w+\.[a-z]{2,}\b", text, re.I):
        raise AuthorizationError("This test permits plain text only, without links, mentions or hashtags.")
    return text


def replace_private(path, data):
    fd, name = tempfile.mkstemp(prefix=".x-state-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(data, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def refresh(credentials, path):
    auth = base64.b64encode(
        (credentials["client_id"] + ":" + credentials["client_secret"]).encode()
    ).decode()
    data = urlencode({"grant_type": "refresh_token", "refresh_token": credentials["refresh_token"]}).encode()
    tokens = fetch_json(Request(TOKEN_URL, data=data, headers={
        "Authorization": "Basic " + auth, "Content-Type": "application/x-www-form-urlencoded"
    }), "Token refresh")
    if not tokens.get("access_token") or not tokens.get("refresh_token"):
        raise AuthorizationError("Token refresh did not return required tokens. Stop and reauthorize.")
    # Persist the rotated token before any subsequent operation.
    replace_private(path, dict(credentials, refresh_token=tokens["refresh_token"]))
    return tokens["access_token"]


def publish(credentials_path, marker, text):
    text = validate_text(text)
    credentials = json.loads(credentials_path.read_text())
    if credentials.get("username", "").casefold() != USERNAME:
        raise AuthorizationError("Credential file is not for the expected Mimbo account.")
    # Reserve a single attempt before contacting X. Never retry an ambiguous write.
    fd = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as stream:
        json.dump({"status": "reserved", "text": text}, stream)
        stream.flush()
        os.fsync(stream.fileno())
    token = refresh(credentials, credentials_path)
    headers = {"Authorization": "Bearer " + token}
    profile = fetch_json(Request(ME_URL, headers=headers), "Account verification").get("data", {})
    if profile.get("username", "").casefold() != USERNAME or profile.get("id") != credentials["user_id"]:
        raise AuthorizationError("Wrong X account. No publish request sent.")
    print("Verified @mimboai. Sending one publish request.")
    replace_private(marker, {"status": "attempting", "text": text})
    result = fetch_json(Request(POST_URL, data=json.dumps({"text": text}).encode(),
                      headers=dict(headers, **{"Content-Type": "application/json"})), "Publish")
    post_id = result.get("data", {}).get("id")
    if not isinstance(post_id, str) or not post_id.isdecimal():
        raise AuthorizationError("Publish outcome unclear. Check the X account; do not retry.")
    replace_private(marker, {"status": "published", "text": text, "post_id": post_id})
    return post_id


def main():
    credentials = HOME / "x-oauth.json"
    marker = HOME / "x-publish-test.json"
    if marker.exists():
        print("A test has already been reserved or attempted. Check your profile; do not retry.")
        return
    if not credentials.is_file():
        raise AuthorizationError("Authorize Mimbo locally first.")
    text = validate_text(input("Paste a fresh reviewed Mimbo draft: "))
    print("Target: @mimboai. One public text post. This may incur an API charge.")
    print("Post:", text)
    if input("Type PUBLISH to approve this exact post: ").strip() != "PUBLISH":
        print("Cancelled. No request sent.")
        return
    post_id = publish(credentials, marker, text)
    print("Published successfully: https://x.com/mimboai/status/" + post_id)


if __name__ == "__main__":
    try:
        main()
    except AuthorizationError as exc:
        raise SystemExit(str(exc) + " Stop and check the account before any retry.") from None
    except (OSError, ValueError, KeyError, TypeError, KeyboardInterrupt):
        raise SystemExit("Test stopped. No automatic retry. Check the account before proceeding.") from None
