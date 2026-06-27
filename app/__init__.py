"""
DevOps Pipeline Visualizer — Flask Application Factory
=======================================================
Creates and configures the Flask application instance.
All configuration is loaded from environment variables via python-dotenv.
"""

import os
from flask import Flask
from dotenv import load_dotenv

# Load .env file for local development
load_dotenv()


def create_app(testing=False):
    """
    Application factory pattern.
    Creates a new Flask app instance with proper configuration.
    
    Args:
        testing (bool): If True, use testing configuration (in-memory SQLite, etc.)
    
    Returns:
        Flask: Configured Flask application instance
    """
    app = Flask(__name__)

    # ── Core Configuration ──────────────────────────────────────────────
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key-change-me")
    app.config["GITHUB_WEBHOOK_SECRET"] = os.getenv("GITHUB_WEBHOOK_SECRET", "")

    # ── Database Configuration ──────────────────────────────────────────
    if testing:
        app.config["DATABASE"] = ":memory:"
    else:
        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "events.db")
        app.config["DATABASE"] = os.getenv("DATABASE_PATH", db_path)

    # ── AWS Configuration ───────────────────────────────────────────────
    app.config["AWS_ACCESS_KEY_ID"] = os.getenv("AWS_ACCESS_KEY_ID", "")
    app.config["AWS_SECRET_ACCESS_KEY"] = os.getenv("AWS_SECRET_ACCESS_KEY", "")
    app.config["AWS_REGION"] = os.getenv("AWS_REGION", "us-east-1")
    app.config["S3_BUCKET_NAME"] = os.getenv("S3_BUCKET_NAME", "")
    app.config["SNS_TOPIC_ARN"] = os.getenv("SNS_TOPIC_ARN", "")

    # ── Initialize Database ─────────────────────────────────────────────
    from app.database import init_db
    init_db(app)

    # ── Register Blueprints / Routes ────────────────────────────────────
    from app.routes import main_bp
    app.register_blueprint(main_bp)

    return app
