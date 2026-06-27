"""
Tests — Webhook Route & Event Parsing
=======================================
Basic pytest tests covering:
  - Dashboard route returns 200
  - Events API returns JSON with correct structure
  - Webhook rejects unsigned requests when secret is set
  - Webhook accepts valid push events
  - Webhook parses PR events correctly
  - Webhook parses deployment events correctly
  - Unsupported event types return 400
"""

import json
import hmac
import hashlib
import pytest

from app import create_app


@pytest.fixture
def app():
    """Create a test Flask application with in-memory SQLite."""
    app = create_app(testing=True)
    app.config["GITHUB_WEBHOOK_SECRET"] = "test-secret-123"
    yield app


@pytest.fixture
def client(app):
    """Create a test client for HTTP requests."""
    return app.test_client()


def _sign_payload(payload_bytes, secret):
    """Generate a valid HMAC-SHA256 signature for a payload."""
    return "sha256=" + hmac.new(
        secret.encode("utf-8"),
        payload_bytes,
        hashlib.sha256,
    ).hexdigest()


# ════════════════════════════════════════════════════════════
# Dashboard Route Tests
# ════════════════════════════════════════════════════════════

class TestDashboard:
    """Tests for the GET / dashboard route."""

    def test_dashboard_returns_200(self, client):
        """Dashboard page should return 200 OK."""
        response = client.get("/")
        assert response.status_code == 200

    def test_dashboard_contains_title(self, client):
        """Dashboard HTML should contain the app title."""
        response = client.get("/")
        assert b"DEVOPS" in response.data


# ════════════════════════════════════════════════════════════
# Events API Tests
# ════════════════════════════════════════════════════════════

class TestEventsAPI:
    """Tests for the GET /events JSON API."""

    def test_events_returns_json(self, client):
        """Events endpoint should return valid JSON."""
        response = client.get("/events")
        assert response.status_code == 200
        assert response.content_type == "application/json"

    def test_events_has_correct_structure(self, client):
        """Events response should contain 'events' list and 'stats' dict."""
        response = client.get("/events")
        data = response.get_json()
        assert "events" in data
        assert "stats" in data
        assert isinstance(data["events"], list)
        assert "total" in data["stats"]
        assert "pushes" in data["stats"]
        assert "pull_requests" in data["stats"]
        assert "deployments" in data["stats"]

    def test_events_starts_empty(self, client):
        """Fresh app should have zero events."""
        response = client.get("/events")
        data = response.get_json()
        assert data["stats"]["total"] == 0


# ════════════════════════════════════════════════════════════
# Webhook Security Tests
# ════════════════════════════════════════════════════════════

class TestWebhookSecurity:
    """Tests for webhook HMAC signature verification."""

    def test_webhook_rejects_no_signature(self, client):
        """Webhook should reject requests without a signature."""
        response = client.post(
            "/webhook",
            data=json.dumps({"action": "test"}),
            content_type="application/json",
            headers={"X-GitHub-Event": "push"},
        )
        assert response.status_code == 403

    def test_webhook_rejects_bad_signature(self, client):
        """Webhook should reject requests with an invalid signature."""
        response = client.post(
            "/webhook",
            data=json.dumps({"action": "test"}),
            content_type="application/json",
            headers={
                "X-GitHub-Event": "push",
                "X-Hub-Signature-256": "sha256=invalid",
            },
        )
        assert response.status_code == 403


# ════════════════════════════════════════════════════════════
# Webhook Push Event Tests
# ════════════════════════════════════════════════════════════

class TestWebhookPush:
    """Tests for webhook push event processing."""

    def test_push_event_accepted(self, client, app):
        """Valid push event with correct signature should return 200."""
        payload = {
            "ref": "refs/heads/main",
            "forced": False,
            "pusher": {"name": "testuser"},
            "head_commit": {
                "message": "feat: add new feature",
                "timestamp": "2025-01-01T12:00:00Z",
            },
            "repository": {"full_name": "user/repo"},
        }
        payload_bytes = json.dumps(payload).encode("utf-8")
        signature = _sign_payload(payload_bytes, "test-secret-123")

        response = client.post(
            "/webhook",
            data=payload_bytes,
            content_type="application/json",
            headers={
                "X-GitHub-Event": "push",
                "X-Hub-Signature-256": signature,
            },
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["event"]["event_type"] == "push"
        assert data["event"]["repo_name"] == "user/repo"
        assert data["event"]["branch"] == "main"
        assert data["event"]["author"] == "testuser"

    def test_push_event_stored_in_db(self, client, app):
        """After a push event, the event should appear in /events."""
        payload = {
            "ref": "refs/heads/develop",
            "forced": False,
            "pusher": {"name": "dev"},
            "head_commit": {
                "message": "chore: update deps",
                "timestamp": "2025-01-01T12:00:00Z",
            },
            "repository": {"full_name": "org/project"},
        }
        payload_bytes = json.dumps(payload).encode("utf-8")
        signature = _sign_payload(payload_bytes, "test-secret-123")

        client.post(
            "/webhook",
            data=payload_bytes,
            content_type="application/json",
            headers={
                "X-GitHub-Event": "push",
                "X-Hub-Signature-256": signature,
            },
        )

        # Check /events
        response = client.get("/events")
        data = response.get_json()
        assert data["stats"]["total"] >= 1
        assert data["stats"]["pushes"] >= 1


# ════════════════════════════════════════════════════════════
# Webhook Pull Request Event Tests
# ════════════════════════════════════════════════════════════

class TestWebhookPullRequest:
    """Tests for webhook pull_request event processing."""

    def test_pr_event_parsed(self, client, app):
        """PR event should be parsed with correct fields."""
        payload = {
            "action": "opened",
            "pull_request": {
                "title": "Add dark mode",
                "merged": False,
                "head": {"ref": "feature/dark-mode"},
                "user": {"login": "contributor"},
                "updated_at": "2025-06-15T10:00:00Z",
            },
            "repository": {"full_name": "org/frontend"},
        }
        payload_bytes = json.dumps(payload).encode("utf-8")
        signature = _sign_payload(payload_bytes, "test-secret-123")

        response = client.post(
            "/webhook",
            data=payload_bytes,
            content_type="application/json",
            headers={
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": signature,
            },
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["event"]["event_type"] == "pull_request"
        assert data["event"]["branch"] == "feature/dark-mode"
        assert data["event"]["author"] == "contributor"
        assert data["event"]["status"] == "open"


# ════════════════════════════════════════════════════════════
# Webhook Deployment Event Tests
# ════════════════════════════════════════════════════════════

class TestWebhookDeployment:
    """Tests for webhook deployment event processing."""

    def test_deployment_event_parsed(self, client, app):
        """Deployment event should be parsed correctly."""
        payload = {
            "deployment": {
                "ref": "v1.2.0",
                "environment": "production",
                "description": "Release v1.2.0",
                "creator": {"login": "deployer"},
                "created_at": "2025-06-15T14:00:00Z",
            },
            "repository": {"full_name": "org/api"},
        }
        payload_bytes = json.dumps(payload).encode("utf-8")
        signature = _sign_payload(payload_bytes, "test-secret-123")

        response = client.post(
            "/webhook",
            data=payload_bytes,
            content_type="application/json",
            headers={
                "X-GitHub-Event": "deployment",
                "X-Hub-Signature-256": signature,
            },
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["event"]["event_type"] == "deployment"
        assert data["event"]["author"] == "deployer"


# ════════════════════════════════════════════════════════════
# Unsupported Event Tests
# ════════════════════════════════════════════════════════════

class TestUnsupportedEvents:
    """Tests for unsupported event types."""

    def test_unsupported_event_returns_400(self, client, app):
        """Unsupported event types should return 400."""
        payload = {"action": "completed"}
        payload_bytes = json.dumps(payload).encode("utf-8")
        signature = _sign_payload(payload_bytes, "test-secret-123")

        response = client.post(
            "/webhook",
            data=payload_bytes,
            content_type="application/json",
            headers={
                "X-GitHub-Event": "check_run",
                "X-Hub-Signature-256": signature,
            },
        )
        assert response.status_code == 400
