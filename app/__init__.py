import logging
import os
from typing import Any, Dict, Optional

from flask import Flask, jsonify, render_template

from app.database import close_db, init_db
from app.routes import main_bp


def _configure_logging() -> None:
    """Configure structured stdout logging for local and container environments."""
    log_level = os.environ.get("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, log_level, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def create_app(test_config: Optional[Dict[str, Any]] = None) -> Flask:
    """Application factory for Student Task Manager."""
    _configure_logging()

    app = Flask(__name__)

    default_db_path = os.path.join(app.root_path, "..", "data", "tasks.db")
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret-change-in-production"),
        DATABASE_PATH=os.path.abspath(
            os.environ.get("DATABASE_PATH", default_db_path)
        ),
    )

    if test_config:
        app.config.update(test_config)

    app.teardown_appcontext(close_db)
    init_db(app)

    app.register_blueprint(main_bp)
    _register_error_handlers(app)

    return app


def _register_error_handlers(app: Flask) -> None:
    """Register clean error pages without exposing stack traces."""

    @app.errorhandler(404)
    def not_found(_error):
        if app.config.get("TESTING"):
            return "Resource not found", 404
        return render_template("index.html", tasks=[], total_count=0, completed_count=0, pending_count=0, error_message="The requested page or task was not found."), 404

    @app.errorhandler(500)
    def server_error(_error):
        app.logger.exception("Unhandled internal server error")
        return jsonify({"error": "An unexpected internal error occurred."}), 500
