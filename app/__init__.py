import os
import sys
import sqlite3
import logging
from flask import Flask, send_from_directory
from flask_cors import CORS

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("hf-downloader")


def create_app():
    app = Flask(__name__)

    from .config import Config
    app.config["MODEL_PATH"] = Config.MODEL_PATH
    app.config["CONFIG_PATH"] = Config.CONFIG_PATH
    app.config["HF_TOKEN"] = Config.HF_TOKEN
    app.config["MAX_CONCURRENT"] = Config.MAX_CONCURRENT
    app.config["MAX_WORKERS"] = Config.MAX_WORKERS

    os.makedirs(Config.CONFIG_PATH, exist_ok=True)
    os.makedirs(Config.MODEL_PATH, exist_ok=True)

    CORS(app)

    # Register blueprints
    from .routes.search import bp as search_bp
    from .routes.downloads import bp as downloads_bp
    from .routes.progress import bp as progress_bp
    from .routes.schedule import bp as schedule_bp
    from .routes.browser import bp as browser_bp
    from .routes.settings import bp as settings_bp

    app.register_blueprint(search_bp)
    app.register_blueprint(downloads_bp)
    app.register_blueprint(progress_bp)
    app.register_blueprint(schedule_bp)
    app.register_blueprint(browser_bp)
    app.register_blueprint(settings_bp)

    from flask import render_template

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/models")
    def models():
        return render_template("models.html")

    @app.route("/downloads")
    def downloads():
        return render_template("downloads.html")

    @app.route("/schedule")
    def schedule():
        return render_template("schedule.html")

    @app.route("/browser")
    def browser():
        return render_template("browser.html")

    @app.route("/settings")
    def settings():
        return render_template("settings.html")

    @app.route("/health")
    def health():
        return {"status": "ok"}

    @app.route("/static/<path:filename>")
    def static_file(filename):
        return send_from_directory(app.static_folder, filename)

    # Initialize services
    with app.app_context():
        from .services.queue import DownloadQueue
        from .services.scheduler import AppScheduler
        from .database import init_db

        init_db()

        download_queue = DownloadQueue(app.config)
        app.extensions["download_queue"] = download_queue

        scheduler = AppScheduler()
        scheduler.start()
        app.extensions["scheduler"] = scheduler

        if Config.HF_TOKEN:
            from huggingface_hub import login
            try:
                login(token=Config.HF_TOKEN)
                logger.info("Authenticated with Hugging Face")
            except Exception as e:
                logger.error(f"Failed to login to HF: {e}")

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=Config.WEB_PORT)
