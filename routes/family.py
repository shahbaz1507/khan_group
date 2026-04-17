"""Family module — rental income and household expenses."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import func
from models import RentalIncome, FamilyExpense, User
from extensions import db
from functools import wraps
from datetime import datetime, date

family_bp = Blueprint('family', __name__)
EXPENSE_CATS = ['food', 'bills', 'misc', 'other']


def get_owner_filter():
    """Return owner_id filter: admin sees all, others see only their own data."""
    if current_user.role == 'admin':
        return None
    return current_user.id


def family_access(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if current_user.role not in ('admin', 'subuser2'):
            flash('Access denied.', 'danger')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated


def get_non_admin_users():
    """Get all non-admin users for admin to select ownership."""
    return User.query.filter(User.role != 'admin').all()


@family_bp.route('/')
@login_required
@family_access
def index():
    owner_filter = get_owner_filter()
    month = request.args.get('month', datetime.utcnow().strftime('%Y-%m'))
    
    incomes_query = RentalIncome.query.filter_by(month=month)
    expenses_query = FamilyExpense.query.filter_by(month=month).order_by(FamilyExpense.date.desc())
    
    if owner_filter:
        incomes_query = incomes_query.filter_by(owner_id=owner_filter)
        expenses_query = expenses_query.filter_by(owner_id=owner_filter)
    
    incomes  = incomes_query.all()
    expenses = expenses_query.all()
    
    total_income  = sum(i.amount for i in incomes)
    total_expense = sum(e.amount for e in expenses)
    
    by_cat = {}
    for e in expenses:
        by_cat.setdefault(e.category, 0)
        by_cat[e.category] += e.amount
    
    return render_template('family/index.html',
        month=month, incomes=incomes, expenses=expenses,
        total_income=total_income, total_expense=total_expense,
        net=total_income-total_expense, by_cat=by_cat, cats=EXPENSE_CATS,
        non_admin_users=get_non_admin_users())


@family_bp.route('/income/add', methods=['POST'])
@login_required
@family_access
def add_income():
    source = request.form.get('source', '').strip()
    amount = request.form.get('amount', type=float)
    month  = request.form.get('month', datetime.utcnow().strftime('%Y-%m'))
    note   = request.form.get('note', '')
    if not source or not amount:
        flash('Source and amount required.', 'danger')
        return redirect(url_for('family.index', month=month))
    
    if current_user.role == 'admin':
        owner_id = request.form.get('owner_id', type=int)
        user_id = current_user.id
    else:
        owner_id = current_user.id
        user_id = current_user.id
    
    db.session.add(RentalIncome(user_id=user_id, owner_id=owner_id, source=source, amount=amount, month=month, note=note))
    db.session.commit()
    flash('Rental income added.', 'success')
    return redirect(url_for('family.index', month=month))


@family_bp.route('/income/<int:iid>/delete', methods=['POST'])
@login_required
@family_access
def delete_income(iid):
    r = RentalIncome.query.get_or_404(iid)
    if current_user.role != 'admin' and r.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('family.index'))
    month = r.month
    db.session.delete(r)
    db.session.commit()
    flash('Income record deleted.', 'success')
    return redirect(url_for('family.index', month=month))


@family_bp.route('/expense/add', methods=['POST'])
@login_required
@family_access
def add_expense():
    cat      = request.form.get('category')
    amount   = request.form.get('amount', type=float)
    desc     = request.form.get('description', '')
    month    = request.form.get('month', datetime.utcnow().strftime('%Y-%m'))
    exp_date = request.form.get('date', str(date.today()))
    if not cat or not amount:
        flash('Category and amount required.', 'danger')
        return redirect(url_for('family.index', month=month))
    
    if current_user.role == 'admin':
        owner_id = request.form.get('owner_id', type=int)
        user_id = current_user.id
    else:
        owner_id = current_user.id
        user_id = current_user.id
    
    db.session.add(FamilyExpense(
        user_id=user_id, owner_id=owner_id, category=cat, amount=amount, description=desc,
        month=month, date=date.fromisoformat(exp_date)
    ))
    db.session.commit()
    flash('Expense added.', 'success')
    return redirect(url_for('family.index', month=month))


@family_bp.route('/expense/<int:eid>/delete', methods=['POST'])
@login_required
@family_access
def delete_expense(eid):
    e = FamilyExpense.query.get_or_404(eid)
    if current_user.role != 'admin' and e.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('family.index'))
    month = e.month
    db.session.delete(e)
    db.session.commit()
    flash('Expense deleted.', 'success')
    return redirect(url_for('family.index', month=month))