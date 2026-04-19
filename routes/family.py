"""Family module — rental income, daily expenses, monthly bills."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import func
from models import RentalIncome, DailyExpense, DailyExpenseItem, MonthlyBill, User
from extensions import db
from functools import wraps
from datetime import datetime, date

family_bp = Blueprint('family', __name__)
EXPENSE_CATS = ['daily', 'bills']


def get_owner_filter():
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
    return User.query.filter(User.role != 'admin').all()


@family_bp.route('/')
@login_required
@family_access
def index():
    owner_filter = get_owner_filter()
    month = request.args.get('month', datetime.utcnow().strftime('%Y-%m'))
    
    daily_expenses = DailyExpense.query.filter_by(month=month, is_deleted=False)
    monthly_bills = MonthlyBill.query.filter_by(month=month, is_deleted=False)
    incomes = RentalIncome.query.filter_by(month=month)
    
    if owner_filter:
        daily_expenses = daily_expenses.filter_by(owner_id=owner_filter)
        monthly_bills = monthly_bills.filter_by(owner_id=owner_filter)
        incomes = incomes.filter_by(owner_id=owner_filter)
    
    daily_expenses = daily_expenses.order_by(DailyExpense.date.desc()).all()
    monthly_bills = monthly_bills.order_by(MonthlyBill.date.desc()).all()
    incomes = incomes.all()
    
    total_income = sum(i.amount for i in incomes)
    total_received = sum(e.total_amount for e in daily_expenses)
    total_expense_items = sum(sum(item.amount for item in e.items) for e in daily_expenses)
    total_bills = sum(b.amount for b in monthly_bills)
    total_expense = total_expense_items + total_bills
    
    return render_template('family/index.html',
        month=month, incomes=incomes, daily_expenses=daily_expenses, monthly_bills=monthly_bills,
        total_income=total_income, total_received=total_received, total_expense_items=total_expense_items,
        total_bills=total_bills, total_expense=total_expense, net=total_received-total_expense,
        cats=EXPENSE_CATS, non_admin_users=get_non_admin_users())


@family_bp.route('/daily/add', methods=['POST'])
@login_required
@family_access
def add_daily_expense():
    exp_date = request.form.get('date', str(date.today()))
    total = request.form.get('total_amount', type=float)
    item_names = request.form.getlist('item_name[]')
    item_amounts = request.form.getlist('item_amount[]')
    
    if not total or not item_names:
        flash('Enter at least one item.', 'danger')
        return redirect(url_for('family.index'))
    
    month = datetime.strptime(exp_date, '%Y-%m-%d').strftime('%Y-%m')
    
    if current_user.role == 'admin':
        owner_id = request.form.get('owner_id', type=int)
        user_id = current_user.id
    else:
        owner_id = current_user.id
        user_id = current_user.id
    
    expense = DailyExpense(user_id=user_id, owner_id=owner_id, date=date.fromisoformat(exp_date),
                      total_amount=total, month=month)
    db.session.add(expense)
    db.session.flush()
    
    for name, amt in zip(item_names, item_amounts):
        if name.strip() and amt:
            db.session.add(DailyExpenseItem(expense_id=expense.id, name=name.strip(), amount=float(amt)))
    
    db.session.commit()
    flash('Daily expense added.', 'success')
    return redirect(url_for('family.index', month=month))


@family_bp.route('/daily/<int:eid>/edit', methods=['GET', 'POST'])
@login_required
@family_access
def edit_daily_expense(eid):
    expense = DailyExpense.query.get_or_404(eid)
    if current_user.role != 'admin' and expense.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('family.index'))
    
    if request.method == 'POST':
        expense.date = date.fromisoformat(request.form.get('date'))
        expense.total_amount = request.form.get('total_amount', type=float)
        
        DailyExpenseItem.query.filter_by(expense_id=eid).delete()
        
        item_names = request.form.getlist('item_name[]')
        item_amounts = request.form.getlist('item_amount[]')
        for name, amt in zip(item_names, item_amounts):
            if name.strip() and amt:
                db.session.add(DailyExpenseItem(expense_id=eid, name=name.strip(), amount=float(amt)))
        
        expense.month = expense.date.strftime('%Y-%m')
        db.session.commit()
        flash('Expense updated.', 'success')
        return redirect(url_for('family.index', month=expense.month))
    
    return render_template('family/edit_daily.html', expense=expense)


@family_bp.route('/daily/<int:eid>/delete', methods=['POST'])
@login_required
@family_access
def delete_daily_expense(eid):
    expense = DailyExpense.query.get_or_404(eid)
    if current_user.role != 'admin' and expense.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('family.index'))
    
    month = expense.month
    expense.is_deleted = True
    db.session.commit()
    flash('Expense deleted.', 'success')
    return redirect(url_for('family.index', month=month))


@family_bp.route('/bill/add', methods=['POST'])
@login_required
@family_access
def add_monthly_bill():
    bill_type = request.form.get('bill_type')
    amount = request.form.get('amount', type=float)
    bill_date = request.form.get('date', str(date.today()))
    month = request.form.get('month', datetime.utcnow().strftime('%Y-%m'))
    
    if not bill_type or not amount:
        flash('Bill type and amount required.', 'danger')
        return redirect(url_for('family.index'))
    
    if current_user.role == 'admin':
        owner_id = request.form.get('owner_id', type=int)
        user_id = current_user.id
    else:
        owner_id = current_user.id
        user_id = current_user.id
    
    db.session.add(MonthlyBill(user_id=user_id, owner_id=owner_id, bill_type=bill_type, amount=amount,
                           month=month, date=date.fromisoformat(bill_date)))
    db.session.commit()
    flash('Bill added.', 'success')
    return redirect(url_for('family.index', month=month))


@family_bp.route('/bill/<int:bid>/edit', methods=['GET', 'POST'])
@login_required
@family_access
def edit_monthly_bill(bid):
    bill = MonthlyBill.query.get_or_404(bid)
    if current_user.role != 'admin' and bill.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('family.index'))
    
    if request.method == 'POST':
        bill.bill_type = request.form.get('bill_type')
        bill.amount = request.form.get('amount', type=float)
        bill.date = date.fromisoformat(request.form.get('date'))
        bill.month = bill.date.strftime('%Y-%m')
        db.session.commit()
        flash('Bill updated.', 'success')
        return redirect(url_for('family.index', month=bill.month))
    
    return render_template('family/edit_bill.html', bill=bill)


@family_bp.route('/bill/<int:bid>/delete', methods=['POST'])
@login_required
@family_access
def delete_monthly_bill(bid):
    bill = MonthlyBill.query.get_or_404(bid)
    if current_user.role != 'admin' and bill.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('family.index'))
    
    month = bill.month
    bill.is_deleted = True
    db.session.commit()
    flash('Bill deleted.', 'success')
    return redirect(url_for('family.index', month=month))


@family_bp.route('/income/add', methods=['POST'])
@login_required
@family_access
def add_income():
    source = request.form.get('source', '').strip()
    amount = request.form.get('amount', type=float)
    month = request.form.get('month', datetime.utcnow().strftime('%Y-%m'))
    note = request.form.get('note', '')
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