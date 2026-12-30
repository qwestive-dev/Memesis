"""One-time local OAuth authorization for Mimbo. Never posts or logs tokens."""
import base64
import getpass
import hashlib
import json
import os
import secrets
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit
import ssl
from urllib.request import Request, urlopen

REDIRECT = "http://localhost:8080/callback"
SCOPES = "tweet.read tweet.write users.read offline.access"
TOKEN_URL = "https://api.x.com/2/oauth2/token"
ME_URL = "https://api.x.com/2/users/me"


class AuthorizationError(Exception):
    """Only fixed, non-sensitive messages may be used here."""


def make_authorization(client_id):
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    url = "https://x.com/i/oauth2/authorize?" + urlencode({
        "response_type": "code", "client_id": client_id,
        "redirect_uri": REDIRECT, "scope": SCOPES, "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256",
    })
    return url, state, verifier


def callback_code(path, state):
    parsed = urlsplit(path)
    params = parse_qs(parsed.query)
    if parsed.path != "/callback" or params.get("state") != [state]:
        return None
    codes = params.get("code", [])
    return codes[0] if len(codes) == 1 and not params.get("error") else None


def get_code(url, state):
    result = []
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass  # Never log the authorization code.
        def do_GET(self):
            code = callback_code(self.path, state)
            if code:
                result.append(code)
            self.send_response(200 if code else 400)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(b"Authorization received. Return to your terminal." if code else b"Invalid callback.")
    with HTTPServer(("localhost", 8080), Handler) as server:
        server.timeout = 1
        print("In your browser, authorize ONLY the Mimbo account.")
        if not webbrowser.open(url):
            print("Open this authorization URL locally:", url)
        deadline = time.monotonic() + 180
        while not result and time.monotonic() < deadline:
            server.handle_request()
    if not result:
        raise AuthorizationError("Authorization timed out or was denied. Start again with a fresh URL.")
    return result[0]


def fetch_json(request, stage):
    try:
        with urlopen(request, timeout=30) as response:
            data = json.load(response)
        if not isinstance(data, dict):
            raise AuthorizationError(f"{stage}: unexpected response format.")
        return data
    except HTTPError as exc:
        # Never print raw API responses, headers, URLs, or user-provided data.
        known = {"invalid_client", "invalid_grant", "invalid_request", "invalid_scope",
                 "unauthorized_client", "unsupported_grant_type", "access_denied"}
        code = ""
        try:
            candidate = json.loads(exc.read(65536)).get("error")
            if isinstance(candidate, str) and candidate in known:
                code = f" ({candidate})"
        except (ValueError, AttributeError, OSError):
            pass
        raise AuthorizationError(f"{stage}: HTTP {exc.code}{code}.") from None
    except URLError as exc:
        reason = "TLS certificate verification failed" if isinstance(exc.reason, ssl.SSLCertVerificationError) else "network connection failed"
        raise AuthorizationError(f"{stage}: {reason}.") from None
    except (ValueError, OSError):
        raise AuthorizationError(f"{stage}: invalid response or connection interrupted.") from None


def main():
    target = Path.home() / ".memesis" / "x-oauth.json"
    if target.exists():
        raise AuthorizationError("Credential file already exists. Do not overwrite it without reviewing your existing setup.")
    expected = input("Mimbo's exact X username (without @): ").strip().lstrip("@").casefold()
    if not expected or not expected.isascii() or not expected.replace("_", "").isalnum():
        raise AuthorizationError("Invalid username.")
    client_id = getpass.getpass("OAuth 2.0 Client ID (hidden): ").strip()
    secret = getpass.getpass("OAuth 2.0 Client Secret (hidden): ").strip()
    if not client_id or not secret:
        raise AuthorizationError("Both credentials are required.")
    url, state, verifier = make_authorization(client_id)
    code = get_code(url, state)
    print("Browser callback accepted. Exchanging authorization code...")
    auth = base64.b64encode(f"{client_id}:{secret}".encode()).decode()
    payload = urlencode({"grant_type": "authorization_code", "code": code,
                         "redirect_uri": REDIRECT, "code_verifier": verifier}).encode()
    tokens = fetch_json(Request(TOKEN_URL, data=payload, headers={
        "Authorization": "Basic " + auth, "Content-Type": "application/x-www-form-urlencoded"}), "Token exchange")
    if not tokens.get("access_token") or not tokens.get("refresh_token"):
        raise AuthorizationError("Token exchange: access or refresh token missing.")
    scope = tokens.get("scope")
    if not isinstance(scope, str) or not set(SCOPES.split()).issubset(set(scope.split())):
        raise AuthorizationError("Token exchange: required OAuth permissions missing.")
    print("Token exchange succeeded. Verifying account identity...")
    profile = fetch_json(Request(ME_URL, headers={"Authorization": "Bearer " + tokens["access_token"]}), "Account verification")
    user = profile.get("data")
    if not isinstance(user, dict) or not isinstance(user.get("username"), str) or not user.get("id"):
        raise AuthorizationError("Account verification: username or ID missing.")
    if user["username"].casefold() != expected:
        raise AuthorizationError("Wrong account authorized. No credentials saved. Revoke the app from that account and try again.")
    target.parent.mkdir(mode=0o700, exist_ok=True)
    if os.name == "posix":
        target.parent.chmod(0o700)
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as out:
        json.dump({"client_id": client_id, "client_secret": secret,
                   "user_id": user["id"], "username": user["username"],
                   "refresh_token": tokens["refresh_token"]}, out)
    print(f"Verified @{user['username']}. Credentials saved locally outside the repository.")
    print("Keep the credential file private. No post was published.")


if __name__ == "__main__":
    try:
        main()
    except AuthorizationError as exc:
        raise SystemExit(f"{exc} No post was published.") from None
    except (OSError, ValueError, KeyError, KeyboardInterrupt):
        # Exception details may include sensitive provider data.
        raise SystemExit("Authorization failed or was cancelled. Check the account, callback URL, scopes and client credentials. No post was published.") from None
