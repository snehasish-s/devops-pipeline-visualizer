"""
Webhook Handler — GitHub Payload Parser
=========================================
Parses incoming GitHub webhook payloads for:
  - push events
  - pull_request events
  - deployment events

Extracts structured data and persists to SQLite.
"""

import json
from datetime import datetime, timezone

from app.database import insert_event


def parse_github_event(event_type, payload, app):
    """
    Route the event to the appropriate parser based on event_type.
    
    Args:
        event_type (str): GitHub event type from X-GitHub-Event header
        payload (dict): The JSON payload body
        app: Flask application instance
    
    Returns:
        dict | None: Parsed event data, or None if unsupported
    """
    parsers = {
        "push": _parse_push,
        "pull_request": _parse_pull_request,
        "deployment": _parse_deployment,
    }

    parser = parsers.get(event_type)
    if parser is None:
        return None

    event_data = parser(payload)
    event_data["event_type"] = event_type
    event_data["payload_json"] = json.dumps(payload, default=str)

    # Persist to SQLite
    event_id = insert_event(app, event_data)
    event_data["id"] = event_id

    return event_data


# ════════════════════════════════════════════════════════════════════════
# PARSER: Push Events
# ════════════════════════════════════════════════════════════════════════
def _parse_push(payload):
    """
    Parse a GitHub push event.
    
    Extracts repo name, branch (from ref), pusher, head commit message,
    and determines status based on whether commits were forced.
    
    Args:
        payload (dict): GitHub push event payload
    
    Returns:
        dict: Structured event data
    """
    ref = payload.get("ref", "")
    branch = ref.replace("refs/heads/", "") if ref.startswith("refs/heads/") else ref

    head_commit = payload.get("head_commit") or {}
    
    return {
        "repo_name": payload.get("repository", {}).get("full_name", "unknown"),
        "branch": branch,
        "author": payload.get("pusher", {}).get("name", "unknown"),
        "commit_message": head_commit.get("message", "No commit message"),
        "timestamp": head_commit.get("timestamp", datetime.now(timezone.utc).isoformat()),
        "status": "forced" if payload.get("forced", False) else "success",
    }


# ════════════════════════════════════════════════════════════════════════
# PARSER: Pull Request Events
# ════════════════════════════════════════════════════════════════════════
def _parse_pull_request(payload):
    """
    Parse a GitHub pull_request event.
    
    Extracts PR action (opened/closed/merged), branch, author,
    PR title, and maps the action to a status badge.
    
    Args:
        payload (dict): GitHub pull_request event payload
    
    Returns:
        dict: Structured event data
    """
    pr = payload.get("pull_request", {})
    action = payload.get("action", "unknown")

    # Map PR actions to meaningful statuses
    status_map = {
        "opened": "open",
        "closed": "merged" if pr.get("merged", False) else "closed",
        "reopened": "open",
        "synchronize": "synced",
        "ready_for_review": "review",
    }

    return {
        "repo_name": payload.get("repository", {}).get("full_name", "unknown"),
        "branch": pr.get("head", {}).get("ref", "unknown"),
        "author": pr.get("user", {}).get("login", "unknown"),
        "commit_message": f"[PR {action}] {pr.get('title', 'No title')}",
        "timestamp": pr.get("updated_at", datetime.now(timezone.utc).isoformat()),
        "status": status_map.get(action, action),
    }


# ════════════════════════════════════════════════════════════════════════
# PARSER: Deployment Events
# ════════════════════════════════════════════════════════════════════════
def _parse_deployment(payload):
    """
    Parse a GitHub deployment event.
    
    Extracts deployment environment, ref, creator, and description.
    
    Args:
        payload (dict): GitHub deployment event payload
    
    Returns:
        dict: Structured event data
    """
    deployment = payload.get("deployment", {})

    return {
        "repo_name": payload.get("repository", {}).get("full_name", "unknown"),
        "branch": deployment.get("ref", "unknown"),
        "author": deployment.get("creator", {}).get("login", "unknown"),
        "commit_message": (
            f"[Deploy to {deployment.get('environment', 'production')}] "
            f"{deployment.get('description', 'No description')}"
        ),
        "timestamp": deployment.get("created_at", datetime.now(timezone.utc).isoformat()),
        "status": deployment.get("environment", "production"),
    }
