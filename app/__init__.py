import os
from flask import Flask
from dotenv import load_dotenv

load_dotenv()

def create_app():
    app = Flask(__name__)
    
    app.config['SECRET_KEY'] = os.getenv("SECRET_KEY", "dev-secret")
    app.config['DATABASE'] = os.path.join(app.instance_path, 'netscan.sqlite')

    os.makedirs(app.instance_path, exist_ok=True)

    from app import models
    app.teardown_appcontext(models.close_db)
    
    from app.routes import bp
    app.register_blueprint(bp)

    with app.app_context():
        models.init_db()

    return app