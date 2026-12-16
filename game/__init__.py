"""HamsterNest application package: Flask app factory."""

from flask import Flask, jsonify

import config
from . import db, i18n
from .logic import hamsters as hamster_logic
from .logic.errors import GameError


def create_app(test_config=None):
    app = Flask(__name__)
    app.config["DATABASE"] = config.DEFAULT_DATABASE
    app.config["LANGUAGE"] = config.DEFAULT_LANGUAGE
    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    from .routes import api, pages

    app.register_blueprint(pages.bp)
    app.register_blueprint(api.bp)

    @app.context_processor
    def inject_template_helpers():
        language = app.config["LANGUAGE"]

        def translate(key, **params):
            return i18n.t(key, lang=language, **params)

        return {
            "t": translate,
            "i18n_json": i18n.strings_json(language),
            "lang": language,
            "game_config": config,
        }

    @app.errorhandler(GameError)
    def handle_game_error(error):
        return jsonify({"error": error.to_dict()}), 400

    with app.app_context():
        connection = db.get_db()
        db.init_db(connection)
        hamster_logic.bootstrap_game(connection)

    return app
