import os
from flask import Flask, render_template

def create_app():
    """
    Application factory.
    Creates and configures the Flask app instance.
    """
    base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    template_dir = os.path.join(base_dir, "templates")
    static_dir = os.path.join(base_dir, "static")

    app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)

    # Core config
    app.config["BASE_DIR"] = base_dir
    app.config["UPLOAD_FOLDER"] = os.path.join(base_dir, "uploads")
    app.config["OUTPUT_FOLDER"] = os.path.join(base_dir, "output")
    app.config["DATABASE"] = os.path.join(base_dir, "redactor.db")

    # Ensure folders exist
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["OUTPUT_FOLDER"], exist_ok=True)
    os.makedirs(os.path.join(app.config["OUTPUT_FOLDER"], "temp"), exist_ok=True)
    os.makedirs(os.path.join(app.config["OUTPUT_FOLDER"], "redactions"), exist_ok=True)
    os.makedirs(os.path.join(app.config["OUTPUT_FOLDER"], "ocr"), exist_ok=True)

    # Initialize database
    from .database import init_db
    with app.app_context():
        init_db()

    # Register blueprints
    from .redactor.routes import redactor_bp
    from .services.settings import settings_bp
    from .services.api import api_bp

    app.register_blueprint(redactor_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(api_bp)

    # Dashboard route
    from .dashboard import get_dashboard_stats

    @app.route("/")
    def dashboard():
        """
        Main dashboard page.
        Shows high-level stats and quick links.
        """
        stats = get_dashboard_stats()
        # FIX: Pass stats as a dictionary, not unpacked
        return render_template("dashboard.html", stats=stats)

    return app
