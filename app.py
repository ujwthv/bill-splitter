from flask import Flask
from config import Config
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
bcrypt = Bcrypt()
login_manager = LoginManager()
csrf = CSRFProtect()

def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)

    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    login_manager.login_view = "auth.login"

    from routes.auth import auth
    from routes.dashboard import dashboard
    from routes.bills import bills

    app.register_blueprint(auth)
    app.register_blueprint(dashboard)
    app.register_blueprint(bills)

    with app.app_context():
        db.create_all()

    return app

app = create_app()
