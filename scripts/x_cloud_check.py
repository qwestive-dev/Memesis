"""Verify Mimbo's cloud OAuth token rotation without publishing any posts."""
import base64
import json
import os
import subprocess
from datetime import datetime
from urllib.parse import urlencode
from urllib.request import Request

from scripts.x_authorize import AuthorizationError, fetch_json, ME_URL, TOKEN_URL
from scripts.x_publish_test import USERNAME

REPOSITORY = "qwestive-dev/Memesis"
SECRET = "MIMBO_X_OAUTH"
FIELDS = {"client_id", "client_secret", "refresh_token", "username", "user_id"}


def gh(args, token, body=None):
    if not token:
        raise AuthorizationError("Missing GitHub token.")
    env = dict(os.environ, GH_TOKEN=token, GH_PROMPT_DISABLED="1")
    env.pop("GH_DEBUG", None)
    try:
        result = subprocess.run(["gh", *args], env=env, input=body, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired):
        raise AuthorizationError("GitHub secret operation interrupted.") from None
    if result.returncode:
        raise AuthorizationError("GitHub secret operation failed; check the scoped rotator token.") 
    return result.stdout


def parse_credentials(raw):
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        raise AuthorizationError("OAuth secret is missing or malformed.") from None
    if not isinstance(data, dict) or set(data) != FIELDS or any(
        not isinstance(data[key], str) or not data[key] for key in FIELDS
    ):
        raise AuthorizationError("OAuth secret fields are invalid.")
    if data["username"].casefold() != USERNAME or not data["user_id"].isdecimal():
        raise AuthorizationError("OAuth secret does not identify the intended account.")
    return data


def timestamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def assert_fresh(run, actions_token, rotator):
    # Repository secrets are snapshotted when a run queues. Refuse stale or rerun snapshots.
    metadata = json.loads(gh(["api", f"repos/{REPOSITORY}/actions/runs/{run}"], actions_token))
    secret = json.loads(gh(["api", f"repos/{REPOSITORY}/actions/secrets/{SECRET}"], rotator))
    if timestamp(secret["updated_at"]) >= timestamp(metadata["created_at"]):
        raise AuthorizationError("OAuth secret changed at or after queue time. Start a fresh workflow run.")


def save_secret(data, rotator):
    gh(["secret", "set", SECRET, "--repo", REPOSITORY], rotator,
       body=json.dumps(data, separators=(",", ":")))


def rotate_and_verify(data, rotate, request=fetch_json):
    # Prove the secret writer works before consuming the refresh token.
    rotate(data)
    auth = base64.b64encode((data["client_id"] + ":" + data["client_secret"]).encode()).decode()
    tokens = request(Request(TOKEN_URL, data=urlencode({
        "grant_type": "refresh_token", "refresh_token": data["refresh_token"]
    }).encode(), headers={"Authorization": "Basic " + auth,
                          "Content-Type": "application/x-www-form-urlencoded"}), "Token refresh")
    if not isinstance(tokens.get("refresh_token"), str) or not tokens["refresh_token"]:
        raise AuthorizationError("No rotated refresh token returned; reauthorize before retrying.")
    # Store rotated credentials immediately. No publish can happen before this succeeds.
    rotate(dict(data, refresh_token=tokens["refresh_token"]))
    if not isinstance(tokens.get("access_token"), str) or not tokens["access_token"]:
        raise AuthorizationError("No access token returned; rotated refresh token was saved.")
    user = request(Request(ME_URL, headers={"Authorization": "Bearer " + tokens["access_token"]}),
                   "Account verification").get("data", {})
    if user.get("username", "").casefold() != USERNAME or user.get("id") != data["user_id"]:
        raise AuthorizationError("Unexpected account identity. No post was attempted.")
    return tokens["access_token"]


def main():
    if os.environ.get("GITHUB_REPOSITORY", "").casefold() != REPOSITORY.casefold():
        raise AuthorizationError("Wrong repository.")
    if os.environ.get("GITHUB_REF") != "refs/heads/main" or os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
        raise AuthorizationError("Run only from main and never use Re-run jobs.")
    run = os.environ.get("GITHUB_RUN_ID", "")
    if not run.isdecimal():
        raise AuthorizationError("Invalid workflow run identifier.")
    data = parse_credentials(os.environ.get("MIMBO_X_OAUTH", ""))
    rotator = os.environ.get("MIMBO_SECRET_ROTATOR", "")
    if not rotator.startswith("github_pat_"):
        raise AuthorizationError("Use a repository-scoped fine-grained token.")
    assert_fresh(run, os.environ.get("RUN_METADATA_TOKEN", ""), rotator)
    rotate_and_verify(data, lambda updated: save_secret(updated, rotator))
    print("Cloud refresh succeeded; rotated secret saved and @mimboai verified. No post was published.")


if __name__ == "__main__":
    try:
        main()
    except AuthorizationError as exc:
        raise SystemExit(str(exc) + " No post was published.") from None
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        raise SystemExit("Cloud check stopped; do not rerun the same workflow. No post was published.") from None
