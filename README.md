# Khan Group Financial Management System

A secure, web-based financial management system built with Flask + SQLite.

---

## 🔐 Default Login Credentials

| Username  | Password    | Access                          |
|-----------|-------------|---------------------------------|
| admin     | Admin@1234  | Full access (all modules)       |
| subuser1  | Sub1@1234   | Transport + School only         |
| subuser2  | Sub2@1234   | Family module only              |

> ⚠️ **Change all passwords immediately after first login via Admin Panel.**

---

## 📁 Project Structure

```
khan_group/
├── app.py              # App factory & entry point
├── extensions.py       # Flask extensions (db, login_manager)
├── models.py           # All database models
├── wsgi.py             # PythonAnywhere WSGI config
├── requirements.txt    # Python dependencies
├── routes/
│   ├── auth.py         # Login / logout
│   ├── dashboard.py    # Main dashboard
│   ├── transport.py    # Transport module
│   ├── school.py       # School module
│   ├── family.py       # Family module
│   ├── loans.py        # Loans & debts
│   ├── reports.py      # PDF reports
│   └── admin.py        # User management + backup
├── templates/
│   ├── base.html       # Layout with sidebar
│   ├── login.html      # Login page
│   ├── dashboard.html  # Dashboard
│   ├── transport/      # Transport templates
│   ├── school/         # School templates
│   ├── family/         # Family templates
│   ├── loans/          # Loans templates
│   ├── reports/        # Report templates
│   └── admin/          # Admin templates
└── instance/
    └── khan_group.db   # SQLite database (auto-created)
```

---

## 🚀 Local Setup

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
python app.py
# → Open http://127.0.0.1:5000
```

---

## ☁️ PythonAnywhere Deployment

### Step 1 — Upload files
Upload the entire `khan_group/` folder to your PythonAnywhere home directory.

### Step 2 — Install dependencies
Open a Bash console on PythonAnywhere:
```bash
cd ~/khan_group
pip3.10 install --user -r requirements.txt
```

### Step 3 — Configure Web App
1. Go to **Web** tab → **Add a new web app**
2. Choose **Manual configuration** → **Python 3.10**
3. Set **Source code**: `/home/<username>/khan_group`
4. Set **Working directory**: `/home/<username>/khan_group`
5. Edit the **WSGI configuration file** — replace its content with `wsgi.py` content
6. Update `YOUR_PYTHONANYWHERE_USERNAME` in `wsgi.py`

### Step 4 — Set Secret Key
In `wsgi.py`, change:
```python
os.environ['SECRET_KEY'] = 'change-this-to-a-long-random-string-in-production'
```

### Step 5 — Reload
Click **Reload** on the Web tab. Your app is live!

---

## 🗄️ Database Backup

- Click **Backup DB** in the sidebar (Admin only) to download a `.db` file
- Store backups securely — they contain all financial data
- The database file is at `instance/khan_group.db`

---

## 📄 PDF Reports

Reports open in a new browser tab.
To save as PDF: press **Ctrl+P** → select **"Save as PDF"** as the printer.

Available report types:
- **Daily** — today's transactions
- **Weekly** — current week (Monday to today)
- **Custom** — any date range you specify

---

## 🔒 Security Notes

- Sessions expire on browser close (no persistent cookies)
- Passwords are hashed with Werkzeug's `pbkdf2:sha256`
- Role-based access control enforced on every route
- No sensitive data in URLs or flash messages

---

## 📊 Modules

| Module    | Features                                                    |
|-----------|-------------------------------------------------------------|
| Transport | Vehicles, monthly income, fuel/maintenance/salary expenses  |
| School    | Vans, students, fee tracking, van expenses                  |
| Family    | Rental income, daily expenses (food/bills/misc)             |
| Loans     | Loan records, payment tracking, remaining balance           |
| Reports   | Daily/weekly/custom PDF reports                             |
| Admin     | User management, password reset, database backup            |
