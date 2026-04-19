"""School service module — vans, students, fees, expenses."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import func
from models import SchoolVan, Student, MonthlyFee, SchoolExpense, User
from extensions import db
from functools import wraps
from datetime import datetime, date

school_bp = Blueprint('school', __name__)
EXPENSE_CATS = ['fuel', 'maintenance', 'salary', 'other']


def get_owner_filter():
    """Return owner_id filter: admin sees all, others see only their own data."""
    if current_user.role == 'admin':
        return None
    return current_user.id


def school_access(f):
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


@school_bp.route('/')
@login_required
@school_access
def index():
    owner_filter = get_owner_filter()
    if owner_filter:
        vans = SchoolVan.query.filter_by(owner_id=owner_filter).all()
    else:
        vans = SchoolVan.query.all()
    
    month = request.args.get('month', datetime.utcnow().strftime('%Y-%m'))
    
    summary = []
    for van in vans:
        income  = db.session.query(func.sum(MonthlyFee.amount))\
                    .join(Student).filter(Student.van_id == van.id,
                                          MonthlyFee.month == month,
                                          MonthlyFee.status == 'paid')
        expense = db.session.query(func.sum(SchoolExpense.amount))\
                    .filter_by(van_id=van.id, month=month)
        if owner_filter:
            income = income.filter(Student.owner_id == owner_filter)
            expense = expense.filter_by(owner_id=owner_filter)
        income  = income.scalar() or 0
        expense = expense.scalar() or 0
        students = Student.query.filter_by(van_id=van.id, is_active=True).count()
        summary.append({'van': van, 'income': income, 'expense': expense,
                        'profit': income - expense, 'students': students})
    
    return render_template('school/index.html', summary=summary, month=month,
                           vans=vans, cats=EXPENSE_CATS, non_admin_users=get_non_admin_users())


@school_bp.route('/van/add', methods=['POST'])
@login_required
@school_access
def add_van():
    name  = request.form.get('name', '').strip()
    plate = request.form.get('plate', '').strip()
    if not name:
        flash('Van name is required.', 'danger')
        return redirect(url_for('school.index'))
    
    if current_user.role == 'admin':
        owner_id = request.form.get('owner_id', type=int)
        user_id = current_user.id
    else:
        owner_id = current_user.id
        user_id = current_user.id
    
    db.session.add(SchoolVan(user_id=user_id, owner_id=owner_id, name=name, plate=plate))
    db.session.commit()
    flash(f'Van "{name}" added.', 'success')
    return redirect(url_for('school.index'))


@school_bp.route('/van/<int:vid>/detail')
@login_required
@school_access
def van_detail(vid):
    van   = SchoolVan.query.get_or_404(vid)
    if current_user.role != 'admin' and van.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('school.index'))
    
    owner_filter = get_owner_filter()
    month = request.args.get('month', datetime.utcnow().strftime('%Y-%m'))
    students = Student.query.filter_by(van_id=vid)
    if owner_filter:
        students = students.filter_by(owner_id=owner_filter)
    students = students.all()
    
    expenses = SchoolExpense.query.filter_by(van_id=vid, month=month)
    if owner_filter:
        expenses = expenses.filter_by(owner_id=owner_filter)
    expenses = expenses.all()
    
    fee_data = []
    total_fees = 0
    total_pending = 0
    for s in students:
        fee = MonthlyFee.query.filter_by(student_id=s.id, month=month).first()
        fee_data.append({'student': s, 'fee': fee})
        if fee and fee.status == 'paid':
            total_fees += fee.amount
        else:
            total_pending += s.monthly_fee
    
    total_exp = sum(e.amount for e in expenses)
    return render_template('school/detail.html',
        van=van, fee_data=fee_data, expenses=expenses,
        total_fees=total_fees, total_pending=total_pending, total_exp=total_exp,
        profit=total_fees-total_exp, month=month, cats=EXPENSE_CATS)


@school_bp.route('/student/add', methods=['POST'])
@login_required
@school_access
def add_student():
    van_id = request.form.get('van_id')
    name   = request.form.get('name', '').strip()
    class_name = request.form.get('class_name', '').strip()
    address = request.form.get('address', '').strip()
    fee    = request.form.get('monthly_fee', type=float)
    if not van_id or not name or not fee:
        flash('All fields required.', 'danger')
        return redirect(url_for('school.index'))
    
    van = SchoolVan.query.get_or_404(van_id)
    if current_user.role != 'admin' and van.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('school.index'))
    
    user_id = current_user.id
    owner_id = van.owner_id
    db.session.add(Student(user_id=user_id, owner_id=owner_id, van_id=int(van_id), 
                           name=name, class_name=class_name, address=address, monthly_fee=fee))
    db.session.commit()
    flash(f'Student "{name}" added.', 'success')
    return redirect(url_for('school.van_detail', vid=int(van_id)))


@school_bp.route('/student/<int:sid>/fees')
@login_required
@school_access
def student_fees(sid):
    """Show fee history for a student."""
    student = Student.query.get_or_404(sid)
    if current_user.role != 'admin' and student.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('school.index'))
    
    fees = MonthlyFee.query.filter_by(student_id=sid).order_by(MonthlyFee.month.desc()).all()
    return render_template('school/student_fees.html', student=student, fees=fees)


@school_bp.route('/fee/add', methods=['POST'])
@login_required
@school_access
def add_fee():
    student_id = request.form.get('student_id')
    amount     = request.form.get('amount', type=float)
    month      = request.form.get('month', datetime.utcnow().strftime('%Y-%m'))
    status     = request.form.get('status', 'unpaid')
    van_id     = request.form.get('van_id')
    
    if not student_id or not amount:
        flash('Student and amount required.', 'danger')
        return redirect(url_for('school.index'))
    
    student = Student.query.get_or_404(student_id)
    van = SchoolVan.query.get_or_404(student.van_id)
    if current_user.role != 'admin' and van.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('school.index'))
    
    user_id = current_user.id
    owner_id = student.owner_id
    
    existing = MonthlyFee.query.filter_by(student_id=int(student_id), month=month).first()
    if existing:
        existing.amount = amount
        existing.status = status
        if status == 'paid':
            existing.paid_date = date.today()
        else:
            existing.paid_date = None
    else:
        paid_date = date.today() if status == 'paid' else None
        db.session.add(MonthlyFee(user_id=user_id, owner_id=owner_id, student_id=int(student_id),
                                  month=month, amount=amount, status=status, paid_date=paid_date))
    db.session.commit()
    flash('Fee record saved.', 'success')
    return redirect(url_for('school.van_detail', vid=int(van_id), month=month))


@school_bp.route('/fee/<int:fid>/toggle', methods=['POST'])
@login_required
@school_access
def toggle_fee(fid):
    """Toggle fee status between paid and unpaid."""
    fee = MonthlyFee.query.get_or_404(fid)
    student = Student.query.get_or_404(fee.student_id)
    if current_user.role != 'admin' and student.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('school.index'))
    
    if fee.status == 'paid':
        fee.status = 'unpaid'
        fee.paid_date = None
    else:
        fee.status = 'paid'
        fee.paid_date = date.today()
    db.session.commit()
    flash(f'Fee marked as {fee.status}.', 'success')
    return redirect(url_for('school.student_fees', sid=fee.student_id))


@school_bp.route('/expense/add', methods=['POST'])
@login_required
@school_access
def add_expense():
    van_id   = request.form.get('van_id')
    cat      = request.form.get('category')
    amount   = request.form.get('amount', type=float)
    desc     = request.form.get('description', '')
    month    = request.form.get('month', datetime.utcnow().strftime('%Y-%m'))
    exp_date = request.form.get('date', str(date.today()))
    if not van_id or not cat or not amount:
        flash('All required fields missing.', 'danger')
        return redirect(url_for('school.index'))
    
    van = SchoolVan.query.get_or_404(van_id)
    if current_user.role != 'admin' and van.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('school.index'))
    
    user_id = current_user.id
    owner_id = van.owner_id
    db.session.add(SchoolExpense(
        user_id=user_id, owner_id=owner_id, van_id=int(van_id), category=cat, amount=amount,
        description=desc, month=month, date=date.fromisoformat(exp_date)
    ))
    db.session.commit()
    flash('Expense added.', 'success')
    return redirect(url_for('school.van_detail', vid=int(van_id), month=month))


@school_bp.route('/student/<int:sid>/edit', methods=['GET', 'POST'])
@login_required
@school_access
def edit_student(sid):
    student = Student.query.get_or_404(sid)
    if current_user.role != 'admin' and student.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('school.index'))
    
    if request.method == 'POST':
        student.name = request.form.get('name', '').strip()
        student.class_name = request.form.get('class_name', '').strip()
        student.address = request.form.get('address', '').strip()
        fee = request.form.get('monthly_fee', type=float)
        if fee:
            student.monthly_fee = fee
        db.session.commit()
        flash('Student updated.', 'success')
        return redirect(url_for('school.van_detail', vid=student.van_id))
    
    return render_template('school/edit_student.html', student=student)


@school_bp.route('/student/<int:sid>/delete', methods=['POST'])
@login_required
@school_access
def delete_student(sid):
    student = Student.query.get_or_404(sid)
    if current_user.role != 'admin' and student.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('school.index'))
    
    van_id = student.van_id
    db.session.delete(student)
    db.session.commit()
    flash('Student deleted.', 'success')
    return redirect(url_for('school.van_detail', vid=van_id))


@school_bp.route('/expense/<int:eid>/edit', methods=['GET', 'POST'])
@login_required
@school_access
def edit_expense(eid):
    expense = SchoolExpense.query.get_or_404(eid)
    if current_user.role != 'admin' and expense.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('school.index'))
    
    van = SchoolVan.query.get_or_404(expense.van_id)
    
    if request.method == 'POST':
        expense.amount = request.form.get('amount', type=float) or expense.amount
        expense.description = request.form.get('description', '').strip()
        expense.date = date.fromisoformat(request.form.get('date'))
        expense.month = expense.date.strftime('%Y-%m')
        expense.category = request.form.get('category', expense.category)
        db.session.commit()
        flash('Expense updated.', 'success')
        return redirect(url_for('school.van_detail', vid=expense.van_id, month=expense.month))
    
    return render_template('school/edit_expense.html', expense=expense, van=van, cats=EXPENSE_CATS)


@school_bp.route('/expense/<int:eid>/delete', methods=['POST'])
@login_required
@school_access
def delete_expense(eid):
    expense = SchoolExpense.query.get_or_404(eid)
    if current_user.role != 'admin' and expense.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('school.index'))
    
    van_id = expense.van_id
    month = expense.month
    db.session.delete(expense)
    db.session.commit()
    flash('Expense deleted.', 'success')
    return redirect(url_for('school.van_detail', vid=van_id, month=month))