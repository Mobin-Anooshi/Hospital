"""
تنظیمات Gunicorn برای اجرای پروژه در محیط Production
سرور: 45.149.78.238:8000
"""
bind = "0.0.0.0:8000"
workers = 3
timeout = 60
accesslog = "-"
errorlog = "-"
loglevel = "info"
