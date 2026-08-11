import os
import sqlite3
from flask import Flask, render_template, session, g
from config import Config
from database.db import close_db, init_db, query_db
from database.seed import seed_database

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Register teardown function
    app.teardown_appcontext(close_db)

    # Context processor to inject user information & unread notifications globally
    @app.context_processor
    def inject_global_context():
        context = {
            'current_user_email': session.get('user_email'),
            'current_user_role': session.get('user_role'),
            'current_user_name': session.get('user_name'),
            'current_user_identifier': session.get('identifier'),
            'unread_notifications_count': 0
        }
        if 'user_id' in session:
            try:
                unread = query_db(
                    'SELECT COUNT(*) as count FROM notifications WHERE user_id = ? AND is_read = 0',
                    (session['user_id'],),
                    one=True
                )
                if unread:
                    context['unread_notifications_count'] = unread['count']
            except Exception:
                pass
        return context

    # Register Blueprints
    from routes.auth_routes import auth_bp
    from routes.admin_routes import admin_bp
    from routes.faculty_routes import faculty_bp
    from routes.student_routes import student_bp
    from routes.api_routes import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(faculty_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(api_bp)

    # Error handlers
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('base.html', error_title="404 - Page Not Found", error_message="The page you requested does not exist or has been moved."), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        return render_template('base.html', error_title="500 - Server Error", error_message="An internal error occurred. Please try again."), 500

    return app

app = create_app()

if __name__ == '__main__':
    # Initialize DB and seed if not present
    if not os.path.exists(Config.DATABASE_PATH):
        print("Database not found. Initializing and seeding...")
        seed_database()
    app.run(host='0.0.0.0', port=5000, debug=True)
