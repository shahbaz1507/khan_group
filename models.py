"""
Khan Group — Database Models
All tables for the financial management system.
"""

from extensions import db
from flask_login import UserMixin
from datetime import datetime, date


# ─────────────────────────────────────────────────────────────────────────────
# AUTH
# ─────────────────────────────────────────────────────────────────────────────

class User(UserMixin, db.Model):
    """System users with role-based access control."""
    __tablename__ = 'users'
    id            = db.Column(db.Integer, primary_key=True)
    username      = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role          = db.Column(db.String(20), nullable=False, default='subuser1')
    # Roles: admin | subuser1 (transport+school) | subuser2 (family)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# TRANSPORT MODULE
# ─────────────────────────────────────────────────────────────────────────────

class Vehicle(db.Model):
    """Transport fleet vehicles (e.g. Hiace)."""
    __tablename__ = 'vehicles'
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    owner_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name        = db.Column(db.String(100), nullable=False)   # e.g. "Hiace #1"
    plate       = db.Column(db.String(50))
    vehicle_type= db.Column(db.String(50), default='Hiace')
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    
    incomes     = db.relationship('TransportIncome',  backref='vehicle', cascade='all,delete', lazy=True)
    expenses    = db.relationship('TransportExpense', backref='vehicle', cascade='all,delete', lazy=True)


class TransportIncome(db.Model):
    """Monthly income entry for a transport vehicle."""
    __tablename__ = 'transport_income'
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    owner_id   = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False)
    amount     = db.Column(db.Float, nullable=False)
    month      = db.Column(db.String(7), nullable=False)   # "YYYY-MM"
    note       = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class TransportExpense(db.Model):
    """Expense entry for a transport vehicle."""
    __tablename__ = 'transport_expenses'
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    owner_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    vehicle_id  = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False)
    category    = db.Column(db.String(50), nullable=False)  # fuel|maintenance|salary|other
    amount      = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(255))
    date        = db.Column(db.Date, default=date.today)
    month       = db.Column(db.String(7), nullable=False)   # "YYYY-MM"
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# SCHOOL MODULE
# ─────────────────────────────────────────────────────────────────────────────

class SchoolVan(db.Model):
    """School service vans."""
    __tablename__ = 'school_vans'
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    owner_id   = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name       = db.Column(db.String(100), nullable=False)
    plate      = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    students   = db.relationship('Student',       backref='van', cascade='all,delete', lazy=True)
    expenses   = db.relationship('SchoolExpense', backref='van', cascade='all,delete', lazy=True)


class Student(db.Model):
    """Student enrolled in a school van."""
    __tablename__ = 'students'
    id           = db.Column(db.Integer, primary_key=True)
    user_id      = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    owner_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    van_id       = db.Column(db.Integer, db.ForeignKey('school_vans.id'), nullable=False)
    name         = db.Column(db.String(100), nullable=False)
    class_name   = db.Column(db.String(50))
    address      = db.Column(db.String(200))
    monthly_fee  = db.Column(db.Float, nullable=False)
    is_active    = db.Column(db.Boolean, default=True)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)
    
    fee_records  = db.relationship('MonthlyFee', backref='student', cascade='all,delete', lazy=True)


class MonthlyFee(db.Model):
    """Monthly fee payment record per student."""
    __tablename__ = 'monthly_fees'
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    owner_id   = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    month      = db.Column(db.String(7), nullable=False)  # "YYYY-MM"
    amount     = db.Column(db.Float, nullable=False)
    status     = db.Column(db.String(10), default='unpaid')  # paid|unpaid
    paid_date  = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class SchoolExpense(db.Model):
    """Expense entry for a school van."""
    __tablename__ = 'school_expenses'
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    owner_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    van_id      = db.Column(db.Integer, db.ForeignKey('school_vans.id'), nullable=False)
    category    = db.Column(db.String(50), nullable=False)  # fuel|maintenance|salary|other
    amount      = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(255))
    date        = db.Column(db.Date, default=date.today)
    month       = db.Column(db.String(7), nullable=False)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# FAMILY MODULE
# ─────────────────────────────────────────────────────────────────────────────

class RentalIncome(db.Model):
    """Rental income records (upper-portion rent etc.)."""
    __tablename__ = 'rental_income'
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    owner_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    source      = db.Column(db.String(150), nullable=False)
    amount      = db.Column(db.Float, nullable=False)
    month       = db.Column(db.String(7), nullable=False)
    note        = db.Column(db.String(255))
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)


class DailyExpense(db.Model):
    """Daily household expense with itemized entries."""
    __tablename__ = 'daily_expenses'
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    owner_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date        = db.Column(db.Date, default=date.today)
    total_amount = db.Column(db.Float, nullable=False)
    month       = db.Column(db.String(7), nullable=False)
    is_deleted  = db.Column(db.Boolean, default=False)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    
    items       = db.relationship('DailyExpenseItem', backref='expense', cascade='all,delete', lazy=True)


class DailyExpenseItem(db.Model):
    """Individual item within a daily expense."""
    __tablename__ = 'daily_expense_items'
    id          = db.Column(db.Integer, primary_key=True)
    expense_id  = db.Column(db.Integer, db.ForeignKey('daily_expenses.id'), nullable=False)
    name        = db.Column(db.String(100), nullable=False)
    amount      = db.Column(db.Float, nullable=False)


class MonthlyBill(db.Model):
    """Monthly bills (gas, electricity, water, internet, maid, grocery)."""
    __tablename__ = 'monthly_bills'
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    owner_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    bill_type   = db.Column(db.String(50), nullable=False)  # gas|electricity|water|internet|maid|grocery
    amount      = db.Column(db.Float, nullable=False)
    month       = db.Column(db.String(7), nullable=False)
    date        = db.Column(db.Date, default=date.today)
    is_deleted  = db.Column(db.Boolean, default=False)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)


class FamilyExpense(db.Model):
    """Legacy daily household expense entries."""
    __tablename__ = 'family_expenses'
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    owner_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    category    = db.Column(db.String(50), nullable=False)
    amount      = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(255))
    date        = db.Column(db.Date, default=date.today)
    month       = db.Column(db.String(7), nullable=False)
    is_deleted  = db.Column(db.Boolean, default=False)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# LOAN / DEBT MODULE
# ─────────────────────────────────────────────────────────────────────────────

class Loan(db.Model):
    """Loan / debt record."""
    __tablename__ = 'loans'
    id           = db.Column(db.Integer, primary_key=True)
    user_id      = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    owner_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    person_name  = db.Column(db.String(150), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    due_date     = db.Column(db.Date, nullable=True)
    note         = db.Column(db.String(255))
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)
    
    payments     = db.relationship('LoanPayment', backref='loan', cascade='all,delete', lazy=True)
    
    @property
    def paid_amount(self):
        return sum(p.amount for p in self.payments)
    
    @property
    def remaining(self):
        return self.total_amount - self.paid_amount


class LoanPayment(db.Model):
    """Individual payment towards a loan."""
    __tablename__ = 'loan_payments'
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    owner_id   = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    loan_id    = db.Column(db.Integer, db.ForeignKey('loans.id'), nullable=False)
    amount     = db.Column(db.Float, nullable=False)
    date       = db.Column(db.Date, default=date.today)
    note       = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
