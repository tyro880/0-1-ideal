from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from config import Config

db = SQLAlchemy()
csrf = CSRFProtect()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    csrf.init_app(app)

    from app.routes.main import main as main_blueprint
    app.register_blueprint(main_blueprint)

    from app.routes.members import members as members_blueprint
    app.register_blueprint(members_blueprint, url_prefix='/members')

    from app.routes.bills import bills as bills_blueprint
    app.register_blueprint(bills_blueprint, url_prefix='/bills')

    from app.routes.ratios import ratios as ratios_blueprint
    app.register_blueprint(ratios_blueprint, url_prefix='/ratios')

    from app.routes.settlement import settlement as settlement_blueprint
    app.register_blueprint(settlement_blueprint, url_prefix='/settlement')

    from app.routes.stats import stats as stats_blueprint
    app.register_blueprint(stats_blueprint, url_prefix='/stats')

    return app


from app import models
