"""Dashboard — aggregated summary across all modules."""
from flask import Blueprint, render_template, request
from flask_login import login_required, current_user
from sqlalchemy import func
from models import (TransportIncome, TransportExpense,
                    MonthlyFee, SchoolExpense,
                    DailyExpense, MonthlyBill, Loan)
from extensions import db
from datetime import datetime

dashboard_bp = Blueprint('dashboard', __name__)


def _current_month():
    return datetime.utcnow().strftime('%Y-%m')


def get_owner_filter():
    """Return owner_id filter: admin sees all, others see only their own data."""
    if current_user.role == 'admin':
        return None
    return current_user.id


@dashboard_bp.route('/dashboard')
@login_required
def index():
    month = request.args.get('month', _current_month())
    owner_filter = get_owner_filter()
    
    # Helper to apply owner filter
    def filter_by_owner(q, owner_col):
        if owner_filter:
            return q.filter(owner_col == owner_filter)
        return q
    
    # ── Transport ──────────────────────────────────────────────────────────
    t_income  = filter_by_owner(
        db.session.query(func.sum(TransportIncome.amount)).filter_by(month=month),
        TransportIncome.owner_id
    ).scalar() or 0
    t_expense = filter_by_owner(
        db.session.query(func.sum(TransportExpense.amount)).filter_by(month=month),
        TransportExpense.owner_id
    ).scalar() or 0
    
    # ── School ─────────────────────────────────────────────────────────────
    s_income  = filter_by_owner(
        db.session.query(func.sum(MonthlyFee.amount)).filter_by(month=month, status='paid'),
        MonthlyFee.owner_id
    ).scalar() or 0
    s_expense = filter_by_owner(
        db.session.query(func.sum(SchoolExpense.amount)).filter_by(month=month),
        SchoolExpense.owner_id
    ).scalar() or 0
    
    # ── Family ─────────────────────────────────────────────────────────────
    f_received = filter_by_owner(
        db.session.query(func.sum(DailyExpense.total_amount)).filter_by(month=month, is_deleted=False),
        DailyExpense.owner_id
    ).scalar() or 0
    f_bills = filter_by_owner(
        db.session.query(func.sum(MonthlyBill.amount)).filter_by(month=month, is_deleted=False),
        MonthlyBill.owner_id
    ).scalar() or 0
    f_expense = f_received + f_bills
    
    total_income  = t_income + s_income + f_received
    total_expense = t_expense + s_expense + f_expense
    net_balance   = total_income - total_expense
    
    # ── Loans ──────────────────────────────────────────────────────────────
    loans_query = Loan.query
    if owner_filter:
        loans_query = loans_query.filter_by(owner_id=owner_filter)
    loans = loans_query.all()
    total_loan_amount    = sum(l.total_amount for l in loans)
    total_loan_remaining = sum(l.remaining    for l in loans)
    
    # ── Chart data (last 6 months) ─────────────────────────────────────────
    chart_labels  = []
    chart_income  = []
    chart_expense = []
    now = datetime.utcnow()
    for i in range(5, -1, -1):
        from dateutil.relativedelta import relativedelta
        m = (now - relativedelta(months=i)).strftime('%Y-%m')
        label = (now - relativedelta(months=i)).strftime('%b %Y')
        chart_labels.append(label)
        
        inc = (
            (filter_by_owner(db.session.query(func.sum(TransportIncome.amount)).filter_by(month=m), TransportIncome.owner_id).scalar() or 0) +
            (filter_by_owner(db.session.query(func.sum(MonthlyFee.amount)).filter_by(month=m, status='paid'), MonthlyFee.owner_id).scalar() or 0) +
            (filter_by_owner(db.session.query(func.sum(DailyExpense.total_amount)).filter_by(month=m, is_deleted=False), DailyExpense.owner_id).scalar() or 0)
        )
        exp = (
            (filter_by_owner(db.session.query(func.sum(TransportExpense.amount)).filter_by(month=m), TransportExpense.owner_id).scalar() or 0) +
            (filter_by_owner(db.session.query(func.sum(SchoolExpense.amount)).filter_by(month=m), SchoolExpense.owner_id).scalar() or 0) +
            (filter_by_owner(db.session.query(func.sum(MonthlyBill.amount)).filter_by(month=m, is_deleted=False), MonthlyBill.owner_id).scalar() or 0)
        )
        chart_income.append(round(inc, 2))
        chart_expense.append(round(exp, 2))
    
    return render_template('dashboard.html',
        month=month,
        t_income=t_income,   t_expense=t_expense,   t_profit=t_income-t_expense,
        s_income=s_income,   s_expense=s_expense,   s_profit=s_income-s_expense,
        f_income=f_received,   f_expense=f_expense,   f_profit=f_received-f_expense,
        total_income=total_income,
        total_expense=total_expense,
        net_balance=net_balance,
        total_loan_amount=total_loan_amount,
        total_loan_remaining=total_loan_remaining,
        loans=loans,
        chart_labels=chart_labels,
        chart_income=chart_income,
        chart_expense=chart_expense,
    )