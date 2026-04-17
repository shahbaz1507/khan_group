# WSGI configuration for PythonAnywhere
# ─────────────────────────────────────────────────────────────────────────────
# In PythonAnywhere:
#   1. Go to Web tab → Add a new web app → Manual configuration → Python 3.10
#   2. Set Source code directory to: /home/<your-username>/khan_group
#   3. Set WSGI configuration file path to this file
#   4. Update the path below with your actual PythonAnywhere username
# ─────────────────────────────────────────────────────────────────────────────

import sys
import os

# ── Update this path with your PythonAnywhere username ───────────────────────
project_home = '/home/YOUR_PYTHONANYWHERE_USERNAME/khan_group'

if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Optional: use a virtualenv (recommended)
# activate_this = project_home + '/venv/bin/activate_this.py'
# with open(activate_this) as f:
#     exec(f.read(), {'__file__': activate_this})

os.environ['SECRET_KEY'] = 'change-this-to-a-long-random-string-in-production'

from app import app as application
