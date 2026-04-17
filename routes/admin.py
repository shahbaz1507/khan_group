"""Admin panel — user management and database backup."""
import os, shutil
from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file
from flask_login import login_required, current_user
from werkzeug.security import generate_password_hash
from models import User
from extensions import db
from functools import wraps
from datetime import datetime

admin_bp = Blueprint('admin', __name__)


def admin_only(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if current_user.role != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/')
@login_required
@admin_only
def index():
    users = User.query.all()
    return render_template('admin/index.html', users=users)


@admin_bp.route('/user/add', methods=['POST'])
@login_required
@admin_only
def add_user():
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '')
    role     = request.form.get('role', 'subuser1')
    if not username or not password:
        flash('Username and password required.', 'danger')
        return redirect(url_for('admin.index'))
    if User.query.filter_by(username=username).first():
        flash('Username already exists.', 'danger')
        return redirect(url_for('admin.index'))
    db.session.add(User(username=username,
                        password_hash=generate_password_hash(password),
                        role=role))
    db.session.commit()
    flash(f'User "{username}" created.', 'success')
    return redirect(url_for('admin.index'))


@admin_bp.route('/user/<int:uid>/delete', methods=['POST'])
@login_required
@admin_only
def delete_user(uid):
    if uid == current_user.id:
        flash("You can't delete yourself.", 'warning')
        return redirect(url_for('admin.index'))
    user = User.query.get_or_404(uid)
    db.session.delete(user)
    db.session.commit()
    flash('User deleted.', 'success')
    return redirect(url_for('admin.index'))


@admin_bp.route('/user/<int:uid>/password', methods=['POST'])
@login_required
@admin_only
def change_password(uid):
    user = User.query.get_or_404(uid)
    new_pw = request.form.get('new_password', '')
    if len(new_pw) < 6:
        flash('Password must be at least 6 characters.', 'danger')
        return redirect(url_for('admin.index'))
    user.password_hash = generate_password_hash(new_pw)
    db.session.commit()
    flash(f'Password updated for {user.username}.', 'success')
    return redirect(url_for('admin.index'))


@admin_bp.route('/user/<int:uid>/edit', methods=['POST'])
@login_required
@admin_only
def edit_user(uid):
    user = User.query.get_or_404(uid)
    new_username = request.form.get('username', '').strip()
    if not new_username:
        flash('Username is required.', 'danger')
        return redirect(url_for('admin.index'))
    
    # Check for duplicate username (exclude current user)
    existing = User.query.filter(User.username == new_username, User.id != uid).first()
    if existing:
        flash('Username already exists.', 'danger')
        return redirect(url_for('admin.index'))
    
    user.username = new_username
    db.session.commit()
    flash(f'Username updated to "{new_username}".', 'success')
    return redirect(url_for('admin.index'))


@admin_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@admin_only
def profile():
    if request.method == 'POST':
        new_username = request.form.get('username', '').strip()
        if not new_username:
            flash('Username is required.', 'danger')
            return redirect(url_for('admin.profile'))
        
        existing = User.query.filter(User.username == new_username, User.id != current_user.id).first()
        if existing:
            flash('Username already exists.', 'danger')
            return redirect(url_for('admin.profile'))
        
        current_user.username = new_username
        db.session.commit()
        flash('Your username has been updated.', 'success')
        return redirect(url_for('admin.profile'))
    
    return render_template('admin/profile.html')


@admin_bp.route('/backup')
@login_required
@admin_only
def backup():
    """Download a copy of the SQLite database file."""
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                           'instance', 'khan_group.db')
    if not os.path.exists(db_path):
        flash('Database file not found.', 'danger')
        return redirect(url_for('admin.index'))
    
    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
    backup_name = f'khan_group_backup_{timestamp}.db'
    backup_path = os.path.join('/tmp', backup_name)
    shutil.copy2(db_path, backup_path)
    
    return send_file(backup_path, as_attachment=True,
                     download_name=backup_name,
                     mimetype='application/octet-stream')
