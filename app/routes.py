"""
Routes — Flask Blueprint
=========================
Defines all HTTP routes:
  GET  /         → Dashboard (HTML)
  GET  /events   → JSON API (events + stats)
  POST /webhook  → GitHub webhook receiver with HMAC verification
"""

import hmac
import hashlib
import json
from flask import Blueprint, request, jsonify, render_template, current_app

from app.database import get_all_events, get_event_stats
from app.webhook_handler import parse_github_event
from app.aws_handler import upload_to_s3, send_sns_notification

main_bp = Blueprint("main", __name__)


def verify_github_signature(payload_body, signature_header, secret):
    """
    Verify the HMAC-SHA256 signature from GitHub's webhook.
    
    GitHub sends the signature in the 'X-Hub-Signature-256' header
    as 'sha256=<hex_digest>'. We recompute it locally and compare
    using constant-time comparison to prevent timing attacks.
    
    Args:
        payload_body (bytes): Raw request body
        signature_header (str): Value of X-Hub-Signature-256 header
        secret (str): The shared webhook secret
    
    Returns:
        bool: True if signature is valid, False otherwise
    """
    if not secret:
        # No secret configured — skip verification (local dev mode)
        return True

    if not signature_header:
        return False

    expected_signature = (
        "sha256="
        + hmac.new(
            secret.encode("utf-8"),
            payload_body,
            hashlib.sha256,
        ).hexdigest()
    )

    return hmac.compare_digest(expected_signature, signature_header)


# ════════════════════════════════════════════════════════════════════════
# ROUTE: Dashboard
# ════════════════════════════════════════════════════════════════════════
@main_bp.route("/")
def dashboard():
    """
    Render the main dashboard page.
    The page auto-refreshes event data via JavaScript fetch().
    """
    return render_template("dashboard.html")


# ════════════════════════════════════════════════════════════════════════
# ROUTE: Events JSON API
# ════════════════════════════════════════════════════════════════════════
@main_bp.route("/events")
def events_api():
    """
    Return all events and stats as JSON.
    Used by the dashboard's auto-refresh JavaScript.
    
    Response format:
    {
        "events": [...],
        "stats": { "total": N, "pushes": N, "pull_requests": N, "deployments": N }
    }
    """
    events = get_all_events(current_app)
    stats = get_event_stats(current_app)
    return jsonify({"events": events, "stats": stats})


# ════════════════════════════════════════════════════════════════════════
# ROUTE: GitHub Webhook Receiver
# ════════════════════════════════════════════════════════════════════════
@main_bp.route("/webhook", methods=["POST"])
def webhook():
    """
    Receive and process GitHub webhook events.
    
    Flow:
      1. Verify HMAC signature (if secret is configured)
      2. Parse the GitHub event payload
      3. Store in SQLite database
      4. Upload JSON log to AWS S3 (graceful failure)
      5. Send SNS notification (graceful failure)
      6. Return 200 OK
    
    Supported events: push, pull_request, deployment
    """
    # ── Step 1: Verify Signature ────────────────────────────────────────
    secret = current_app.config.get("GITHUB_WEBHOOK_SECRET", "")
    signature = request.headers.get("X-Hub-Signature-256", "")

    if not verify_github_signature(request.data, signature, secret):
        return jsonify({"error": "Invalid signature"}), 403

    # ── Step 2: Parse Event ─────────────────────────────────────────────
    event_type = request.headers.get("X-GitHub-Event", "unknown")
    payload = request.get_json(silent=True) or {}

    if event_type == "ping":
        return jsonify({"status": "ok", "message": "pong"}), 200

    event_data = parse_github_event(event_type, payload, current_app)

    if event_data is None:
        return jsonify({"error": "Unsupported event type"}), 400

    # ── Step 3: Upload to S3 (non-blocking, graceful) ───────────────────
    upload_to_s3(event_data, current_app)

    # ── Step 4: Send SNS Notification (non-blocking, graceful) ──────────
    send_sns_notification(event_data, current_app)

    # ── Step 5: Return success ──────────────────────────────────────────
    return jsonify({"status": "ok", "event": event_data}), 200
