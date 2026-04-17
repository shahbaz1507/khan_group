"""Loan / Debt module — records and payments."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import Loan, LoanPayment, User
from extensions import db
from datetime import date

loans_bp = Blueprint('loans', __name__)


def get_owner_filter():
    """Return owner_id filter: admin sees all, others see only their own data."""
    if current_user.role == 'admin':
        return None
    return current_user.id


def get_non_admin_users():
    """Get all non-admin users for admin to select ownership."""
    return User.query.filter(User.role != 'admin').all()


def admin_only(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if current_user.role != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated


@loans_bp.route('/')
@login_required
@admin_only
def index():
    owner_filter = get_owner_filter()
    if owner_filter:
        loans = Loan.query.filter_by(owner_id=owner_filter).order_by(Loan.created_at.desc()).all()
    else:
        loans = Loan.query.order_by(Loan.created_at.desc()).all()
    return render_template('loans/index.html', loans=loans, non_admin_users=get_non_admin_users())


@loans_bp.route('/add', methods=['POST'])
@login_required
@admin_only
def add_loan():
    person = request.form.get('person_name', '').strip()
    total  = request.form.get('total_amount', type=float)
    note   = request.form.get('note', '')
    due    = request.form.get('due_date')
    if not person or not total:
        flash('Name and amount required.', 'danger')
        return redirect(url_for('loans.index'))
    due_date = date.fromisoformat(due) if due else None
    
    if current_user.role == 'admin':
        owner_id = request.form.get('owner_id', type=int)
        user_id = current_user.id
    else:
        owner_id = current_user.id
        user_id = current_user.id
    
    db.session.add(Loan(user_id=user_id, owner_id=owner_id, person_name=person, total_amount=total, note=note, due_date=due_date))
    db.session.commit()
    flash(f'Loan record for "{person}" added.', 'success')
    return redirect(url_for('loans.index'))


@loans_bp.route('/<int:lid>/delete', methods=['POST'])
@login_required
@admin_only
def delete_loan(lid):
    loan = Loan.query.get_or_404(lid)
    if current_user.role != 'admin' and loan.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('loans.index'))
    db.session.delete(loan)
    db.session.commit()
    flash('Loan record deleted.', 'success')
    return redirect(url_for('loans.index'))


@loans_bp.route('/<int:lid>/payment', methods=['POST'])
@login_required
@admin_only
def add_payment(lid):
    loan   = Loan.query.get_or_404(lid)
    if current_user.role != 'admin' and loan.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('loans.index'))
    amount = request.form.get('amount', type=float)
    note   = request.form.get('note', '')
    pay_date = request.form.get('date', str(date.today()))
    if not amount or amount <= 0:
        flash('Valid amount required.', 'danger')
        return redirect(url_for('loans.index'))
    if amount > loan.remaining:
        flash(f'Payment exceeds remaining balance (PKR {loan.remaining:,.0f}).', 'warning')
        return redirect(url_for('loans.index'))
    user_id = current_user.id
    owner_id = loan.owner_id
    db.session.add(LoanPayment(user_id=user_id, owner_id=owner_id, loan_id=lid, amount=amount, note=note,
                               date=date.fromisoformat(pay_date)))
    db.session.commit()
    flash(f'Payment of PKR {amount:,.0f} recorded.', 'success')
    return redirect(url_for('loans.index'))