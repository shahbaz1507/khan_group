"""Transport module — vehicles, income, expenses."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import func
from models import Vehicle, TransportIncome, TransportExpense, User
from extensions import db
from functools import wraps
from datetime import datetime, date

transport_bp = Blueprint('transport', __name__)

EXPENSE_CATS = ['fuel', 'maintenance', 'salary', 'other']


def get_owner_filter():
    """Return owner_id filter: admin sees all, others see only their own data."""
    if current_user.role == 'admin':
        return None
    return current_user.id


def transport_access(f):
    """Allow admin and subuser1 only."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if current_user.role not in ('admin', 'subuser1'):
            flash('Access denied.', 'danger')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated


def get_non_admin_users():
    """Get all non-admin users for admin to select ownership."""
    return User.query.filter(User.role != 'admin').all()


@transport_bp.route('/')
@login_required
@transport_access
def index():
    owner_filter = get_owner_filter()
    if owner_filter:
        vehicles = Vehicle.query.filter_by(owner_id=owner_filter).all()
    else:
        vehicles = Vehicle.query.all()
    
    month = request.args.get('month', datetime.utcnow().strftime('%Y-%m'))
    
    summary = []
    for v in vehicles:
        income  = db.session.query(func.sum(TransportIncome.amount))\
                    .filter_by(vehicle_id=v.id, month=month)
        expense = db.session.query(func.sum(TransportExpense.amount))\
                    .filter_by(vehicle_id=v.id, month=month)
        if owner_filter:
            income = income.filter_by(owner_id=owner_filter)
            expense = expense.filter_by(owner_id=owner_filter)
        income  = income.scalar() or 0
        expense = expense.scalar() or 0
        summary.append({'vehicle': v, 'income': income, 'expense': expense, 'profit': income - expense})
    
    return render_template('transport/index.html', summary=summary, month=month,
                           vehicles=vehicles, cats=EXPENSE_CATS, non_admin_users=get_non_admin_users())


@transport_bp.route('/vehicle/add', methods=['POST'])
@login_required
@transport_access
def add_vehicle():
    name  = request.form.get('name', '').strip()
    plate = request.form.get('plate', '').strip()
    vtype = request.form.get('vehicle_type', 'Hiace').strip()
    if not name:
        flash('Vehicle name is required.', 'danger')
        return redirect(url_for('transport.index'))
    
    if current_user.role == 'admin':
        owner_id = request.form.get('owner_id', type=int)
        user_id = current_user.id
    else:
        owner_id = current_user.id
        user_id = current_user.id
    
    db.session.add(Vehicle(user_id=user_id, owner_id=owner_id, name=name, plate=plate, vehicle_type=vtype))
    db.session.commit()
    flash(f'Vehicle "{name}" added.', 'success')
    return redirect(url_for('transport.index'))


@transport_bp.route('/vehicle/<int:vid>/delete', methods=['POST'])
@login_required
@transport_access
def delete_vehicle(vid):
    v = Vehicle.query.get_or_404(vid)
    if current_user.role != 'admin' and v.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('transport.index'))
    db.session.delete(v)
    db.session.commit()
    flash('Vehicle deleted.', 'success')
    return redirect(url_for('transport.index'))


@transport_bp.route('/income/add', methods=['POST'])
@login_required
@transport_access
def add_income():
    vid    = request.form.get('vehicle_id')
    amount = request.form.get('amount', type=float)
    month  = request.form.get('month', datetime.utcnow().strftime('%Y-%m'))
    note   = request.form.get('note', '')
    if not vid or not amount:
        flash('Vehicle and amount are required.', 'danger')
        return redirect(url_for('transport.index'))
    
    vehicle = Vehicle.query.get_or_404(vid)
    if current_user.role != 'admin' and vehicle.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('transport.index'))
    
    user_id = current_user.id
    owner_id = vehicle.owner_id
    db.session.add(TransportIncome(user_id=user_id, owner_id=owner_id, vehicle_id=int(vid), amount=amount, month=month, note=note))
    db.session.commit()
    flash('Income entry added.', 'success')
    return redirect(url_for('transport.index', month=month))


@transport_bp.route('/expense/add', methods=['POST'])
@login_required
@transport_access
def add_expense():
    vid    = request.form.get('vehicle_id')
    cat    = request.form.get('category')
    amount = request.form.get('amount', type=float)
    desc   = request.form.get('description', '')
    month  = request.form.get('month', datetime.utcnow().strftime('%Y-%m'))
    exp_date = request.form.get('date', str(date.today()))
    if not vid or not cat or not amount:
        flash('Vehicle, category, and amount are required.', 'danger')
        return redirect(url_for('transport.index'))
    
    vehicle = Vehicle.query.get_or_404(vid)
    if current_user.role != 'admin' and vehicle.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('transport.index'))
    
    user_id = current_user.id
    owner_id = vehicle.owner_id
    db.session.add(TransportExpense(
        user_id=user_id, owner_id=owner_id, vehicle_id=int(vid), category=cat, amount=amount,
        description=desc, month=month, date=date.fromisoformat(exp_date)
    ))
    db.session.commit()
    flash('Expense entry added.', 'success')
    return redirect(url_for('transport.index', month=month))


@transport_bp.route('/vehicle/<int:vid>/detail')
@login_required
@transport_access
def vehicle_detail(vid):
    v     = Vehicle.query.get_or_404(vid)
    if current_user.role != 'admin' and v.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('transport.index'))
    
    month = request.args.get('month', datetime.utcnow().strftime('%Y-%m'))
    owner_filter = get_owner_filter()
    
    incomes  = TransportIncome.query.filter_by(vehicle_id=vid, month=month)
    expenses = TransportExpense.query.filter_by(vehicle_id=vid, month=month)
    if owner_filter:
        incomes = incomes.filter_by(owner_id=owner_filter)
        expenses = expenses.filter_by(owner_id=owner_filter)
    incomes  = incomes.all()
    expenses = expenses.all()
    
    total_in  = sum(i.amount for i in incomes)
    total_exp = sum(e.amount for e in expenses)
    return render_template('transport/detail.html',
        v=v, incomes=incomes, expenses=expenses,
        total_in=total_in, total_exp=total_exp,
        profit=total_in-total_exp, month=month, cats=EXPENSE_CATS)
