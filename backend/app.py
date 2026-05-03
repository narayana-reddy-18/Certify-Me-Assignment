import os
from flask import Flask, jsonify, request
from flask_login import LoginManager
from config import Config
from models import db, Admin

login_manager = LoginManager()
login_manager.login_view = "main.login"


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)

    from routes import main
    app.register_blueprint(main)

    return app


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Admin, int(user_id))


@login_manager.unauthorized_handler
def unauthorized():
    if request.path.startswith("/api/"):
        return jsonify({"error": "Authentication required"}), 401
    return jsonify({"error": "Unauthorized"}), 401


app = create_app()


if __name__ == "__main__":
    print("🚀 Starting Flask server...")

    with app.app_context():
        db.create_all()

    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)