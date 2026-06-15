#!/bin/bash
# اسکریپت راه‌اندازی PostgreSQL برای پروژه بیمارستان قیاسی
# اجرا روی سرور 45.149.78.238 با دسترسی root یا sudo

set -e

DB_NAME="hospital_qiyasi"
DB_USER="hospital_user"
DB_PASSWORD="REPLACE_WITH_VALUE_FROM_ENV_FILE"

echo "Installing PostgreSQL..."
apt-get update
apt-get install -y postgresql postgresql-contrib

echo "Creating database and user..."
sudo -u postgres psql <<EOF
CREATE DATABASE ${DB_NAME};
CREATE USER ${DB_USER} WITH PASSWORD '${DB_PASSWORD}';
ALTER ROLE ${DB_USER} SET client_encoding TO 'utf8';
ALTER ROLE ${DB_USER} SET default_transaction_isolation TO 'read committed';
ALTER ROLE ${DB_USER} SET timezone TO 'Asia/Tehran';
GRANT ALL PRIVILEGES ON DATABASE ${DB_NAME} TO ${DB_USER};
\c ${DB_NAME}
GRANT ALL ON SCHEMA public TO ${DB_USER};
EOF

echo "Done. Update .env with DB_PASSWORD=${DB_PASSWORD}"
