"""Reports module — generate downloadable PDF reports."""
from flask import Blueprint, render_template, request, send_file, Response
from flask_login import login_required, current_user
from sqlalchemy import func
from models import (TransportIncome, TransportExpense, Vehicle,
                    MonthlyFee, SchoolExpense, SchoolVan, Student,
                    RentalIncome, FamilyExpense, Loan)
from extensions import db
from datetime import datetime, date, timedelta
from io import BytesIO
import os

reports_bp = Blueprint('reports', __name__)


def get_owner_filter():
    """Return owner_id filter: admin sees all, others see only their own data."""
    if current_user.role == 'admin':
        return None
    return current_user.id


def _gather_data(start_date, end_date):
    """Collect all financial data between two dates."""
    def month_range(d1, d2):
        """All YYYY-MM strings in [d1, d2]."""
        months = set()
        cur = d1.replace(day=1)
        end = d2.replace(day=1)
        while cur <= end:
            months.add(cur.strftime('%Y-%m'))
            if cur.month == 12:
                cur = cur.replace(year=cur.year+1, month=1)
            else:
                cur = cur.replace(month=cur.month+1)
        return months
    
    owner_filter = get_owner_filter()
    months = list(month_range(start_date, end_date))
    
    # Helper for filtering
    def filter_owner(q, owner_col):
        if owner_filter:
            return q.filter(owner_col == owner_filter)
        return q
    
    # Transport
    t_incomes  = filter_owner(TransportIncome.query.filter(TransportIncome.month.in_(months)), TransportIncome.owner_id).all()
    t_expenses = filter_owner(TransportExpense.query.filter(
        TransportExpense.month.in_(months),
        TransportExpense.date >= start_date,
        TransportExpense.date <= end_date), TransportExpense.owner_id).all()
    
    # School
    s_fees     = filter_owner(MonthlyFee.query.filter(MonthlyFee.month.in_(months), MonthlyFee.status=='paid'), MonthlyFee.owner_id).all()
    s_expenses = filter_owner(SchoolExpense.query.filter(
        SchoolExpense.month.in_(months),
        SchoolExpense.date >= start_date,
        SchoolExpense.date <= end_date), SchoolExpense.owner_id).all()
    
    # Family
    f_incomes  = filter_owner(RentalIncome.query.filter(RentalIncome.month.in_(months)), RentalIncome.owner_id).all()
    f_expenses = filter_owner(FamilyExpense.query.filter(
        FamilyExpense.month.in_(months),
        FamilyExpense.date >= start_date,
        FamilyExpense.date <= end_date), FamilyExpense.owner_id).all()
    
    # Loans
    loans_query = Loan.query
    if owner_filter:
        loans_query = loans_query.filter_by(owner_id=owner_filter)
    loans = loans_query.all()
    
    total_income  = (sum(i.amount for i in t_incomes) +
                     sum(f.amount for f in s_fees) +
                     sum(i.amount for i in f_incomes))
    total_expense = (sum(e.amount for e in t_expenses) +
                     sum(e.amount for e in s_expenses) +
                     sum(e.amount for e in f_expenses))
    
    return dict(
        t_incomes=t_incomes,   t_expenses=t_expenses,
        s_fees=s_fees,         s_expenses=s_expenses,
        f_incomes=f_incomes,   f_expenses=f_expenses,
        loans=loans,
        total_income=total_income,
        total_expense=total_expense,
        net=total_income-total_expense,
        total_loan_remaining=sum(l.remaining for l in loans),
    )


@reports_bp.route('/')
@login_required
def index():
    today = date.today()
    return render_template('reports/index.html', today=today)


@reports_bp.route('/pdf')
@login_required
def generate_pdf():
    """Generate an HTML-based PDF-ready report."""
    report_type = request.args.get('type', 'daily')  # daily | weekly | custom
    today = date.today()
    
    if report_type == 'daily':
        start = end = today
        title = f"Daily Report — {today.strftime('%d %B %Y')}"
    elif report_type == 'weekly':
        start = today - timedelta(days=today.weekday())
        end   = today
        title = f"Weekly Report — {start.strftime('%d %b')} to {end.strftime('%d %b %Y')}"
    else:
        start_str = request.args.get('start', str(today))
        end_str   = request.args.get('end',   str(today))
        start = date.fromisoformat(start_str)
        end   = date.fromisoformat(end_str)
        title = f"Report — {start.strftime('%d %b %Y')} to {end.strftime('%d %b %Y')}"
    
    data = _gather_data(start, end)
    generated_at = datetime.utcnow().strftime('%d %B %Y, %H:%M UTC')
    
    html = render_template('reports/pdf_report.html',
        title=title, start=start, end=end, generated_at=generated_at,
        **data)
    
    return Response(html, mimetype='text/html',
                    headers={'Content-Disposition': 'inline'})