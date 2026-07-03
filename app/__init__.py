from flask import Flask


def create_app(testing=False):
    app = Flask(__name__)
    app.config['TESTING'] = testing

    from app.routes import main
    app.register_blueprint(main)

    return app
