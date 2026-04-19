"""Reports module — generate downloadable PDF reports."""
from flask import Blueprint, render_template, request, send_file, Response
from flask_login import login_required, current_user
from sqlalchemy import func
from models import (TransportIncome, TransportExpense, Vehicle,
                    MonthlyFee, SchoolExpense, SchoolVan, Student,
                    RentalIncome, DailyExpense, MonthlyBill, Loan)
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


def _gather_data(start_date, end_date, module='all'):
    """Collect financial data between two dates, optionally filtered by module."""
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
    
    def filter_owner(q, owner_col):
        if owner_filter:
            return q.filter(owner_col == owner_filter)
        return q
    
    t_incomes = t_expenses = s_fees = s_expenses = f_incomes = f_daily = f_bills = []
    loans = []
    
    if module in ('all', 'transport'):
        t_incomes  = filter_owner(TransportIncome.query.filter(TransportIncome.month.in_(months)), TransportIncome.owner_id).all()
        t_expenses = filter_owner(TransportExpense.query.filter(
            TransportExpense.month.in_(months),
            TransportExpense.date >= start_date,
            TransportExpense.date <= end_date), TransportExpense.owner_id).all()
    
    if module in ('all', 'school'):
        s_fees     = filter_owner(MonthlyFee.query.filter(MonthlyFee.month.in_(months), MonthlyFee.status == 'paid'), MonthlyFee.owner_id).all()
        s_expenses = filter_owner(SchoolExpense.query.filter(
            SchoolExpense.month.in_(months),
            SchoolExpense.date >= start_date,
            SchoolExpense.date <= end_date), SchoolExpense.owner_id).all()
    
    if module in ('all', 'family'):
        f_incomes  = filter_owner(RentalIncome.query.filter(RentalIncome.month.in_(months)), RentalIncome.owner_id).all()
        f_daily = filter_owner(DailyExpense.query.filter(
            DailyExpense.month.in_(months),
            DailyExpense.is_deleted == False), DailyExpense.owner_id).all()
        f_bills = filter_owner(MonthlyBill.query.filter(
            MonthlyBill.month.in_(months),
            MonthlyBill.is_deleted == False), MonthlyBill.owner_id).all()
    
    loans_query = Loan.query
    if owner_filter:
        loans_query = loans_query.filter_by(owner_id=owner_filter)
    loans = loans_query.all()
    
    total_income  = (sum(i.amount for i in t_incomes) +
                     sum(f.amount for f in s_fees) +
                     sum(i.amount for i in f_incomes))
    total_expense = (sum(e.amount for e in t_expenses) +
                     sum(e.amount for e in s_expenses) +
                     sum(e.total_amount for e in f_daily) +
                     sum(b.amount for b in f_bills))
    
    t_income = sum(i.amount for i in t_incomes)
    t_expense = sum(e.amount for e in t_expenses)
    s_income = sum(f.amount for f in s_fees)
    s_expense = sum(e.amount for e in s_expenses)
    f_income = sum(i.amount for i in f_incomes)
    f_expense = sum(e.total_amount for e in f_daily) + sum(b.amount for b in f_bills)
    
    return dict(
        t_incomes=t_incomes,   t_expenses=t_expenses, t_income=t_income, t_expense=t_expense, t_profit=t_income-t_expense,
        s_fees=s_fees,         s_expenses=s_expenses, s_income=s_income, s_expense=s_expense, s_profit=s_income-s_expense,
        f_incomes=f_incomes,   f_daily=f_daily, f_bills=f_bills, f_income=f_income, f_expense=f_expense, f_profit=f_income-f_expense,
        loans=loans,
        total_income=total_income,
        total_expense=total_expense,
        net=total_income-total_expense,
        total_loan_remaining=sum(l.remaining for l in loans),
        module=module,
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
    report_type = request.args.get('type', 'daily')
    module = request.args.get('module', 'all')
    download = request.args.get('download', 'false').lower() == 'true'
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
    
    if module != 'all':
        module_names = {'transport': 'Khan Transport', 'school': 'Khan School', 'family': 'Khan Family'}
        title = f"{module_names.get(module, module).title()} — {title}"
    
    data = _gather_data(start, end, module)
    generated_at = datetime.utcnow().strftime('%d %B %Y, %H:%M UTC')
    
    html = render_template('reports/pdf_report.html',
        title=title, start=start, end=end, generated_at=generated_at,
        **data)
    
    headers = {'Content-Disposition': 'inline'}
    if download:
        filename = f"report_{module}_{start}_{end}.html".replace(' ', '_')
        headers['Content-Disposition'] = f'attachment; filename={filename}'
    
    return Response(html, mimetype='text/html', headers=headers)