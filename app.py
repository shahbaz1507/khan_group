"""
Khan Group Financial Management System
Main Flask application entry point
"""

from flask import Flask
from extensions import db, login_manager
from models import User
import os

def create_app():
    app = Flask(__name__)
    
    # ─── Configuration ────────────────────────────────────────────────────────
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'khan-group-secret-key-2024-change-in-prod')
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///khan_group.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SESSION_PERMANENT'] = False          # Session dies on browser close
    app.config['PERMANENT_SESSION_LIFETIME'] = 3600  # 1 hour max
    
    # ─── Initialize extensions ────────────────────────────────────────────────
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # ─── Register blueprints ──────────────────────────────────────────────────
    from routes.auth import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.transport import transport_bp
    from routes.school import school_bp
    from routes.family import family_bp
    from routes.loans import loans_bp
    from routes.reports import reports_bp
    from routes.admin import admin_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(transport_bp, url_prefix='/transport')
    app.register_blueprint(school_bp, url_prefix='/school')
    app.register_blueprint(family_bp, url_prefix='/family')
    app.register_blueprint(loans_bp, url_prefix='/loans')
    app.register_blueprint(reports_bp, url_prefix='/reports')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    
    # ─── Create tables and seed default users ─────────────────────────────────
    with app.app_context():
        db.create_all()
        _seed_users()
    
    return app


def _seed_users():
    """Create default users if they don't exist yet."""
    from models import User
    from werkzeug.security import generate_password_hash
    
    defaults = [
        {'username': 'admin',   'password': 'Admin@1234',  'role': 'admin'},
        {'username': 'subuser1','password': 'Sub1@1234',   'role': 'subuser1'},
        {'username': 'subuser2','password': 'Sub2@1234',   'role': 'subuser2'},
    ]
    for u in defaults:
        if not User.query.filter_by(username=u['username']).first():
            user = User(
                username=u['username'],
                password_hash=generate_password_hash(u['password']),
                role=u['role']
            )
            db.session.add(user)
    db.session.commit()


app = create_app()

if __name__ == '__main__':
    app.run(debug=True)
