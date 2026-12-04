from pathlib import Path

from flask import Flask, render_template


ROOT_DIR = Path(__file__).resolve().parent.parent


def create_app():
    app = Flask(
        __name__,
        template_folder=str(ROOT_DIR / "templates"),
        static_folder=str(ROOT_DIR / "static")
    )

    @app.get("/")
    def index():
        return render_template("index.html")

    return app