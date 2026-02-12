#!/bin/bash
# Deploy script for Oracle Linux (run as root)
# Usage: sudo bash deploy_to_oracle_linux.sh <GIT_REPO_URL>

set -euo pipefail
GIT_REPO_URL=${1:-}
if [ -z "$GIT_REPO_URL" ]; then
  echo "Usage: sudo bash $0 <GIT_REPO_URL>"
  exit 1
fi

DEPLOY_USER=deploy
APP_DIR=/home/$DEPLOY_USER/app
PYTHON=python3

# 1) create deploy user
if ! id -u $DEPLOY_USER >/dev/null 2>&1; then
  useradd -m -s /bin/bash $DEPLOY_USER
  echo "Created user $DEPLOY_USER"
fi

# 2) install system packages
yum update -y
yum install -y epel-release
yum install -y git gcc make openssl-devel bzip2-devel libffi-devel zlib-devel wget nginx firewalld python3 python3-venv python3-devel

# 3) clone app as deploy
mkdir -p $APP_DIR
chown $DEPLOY_USER:$DEPLOY_USER /home/$DEPLOY_USER
sudo -u $DEPLOY_USER bash -c "cd /home/$DEPLOY_USER && git clone $GIT_REPO_URL app || (cd app && git pull)"

# 4) create venv and install pip deps
sudo -u $DEPLOY_USER bash -c "cd $APP_DIR && $PYTHON -m venv .venv && source .venv/bin/activate && pip install --upgrade pip setuptools wheel && if [ -f requirements.txt ]; then pip install -r requirements.txt; fi"

# 5) (optional) Oracle Instant Client steps are left to operator (download RPMs and install)
# 6) place systemd unit and nginx conf (files provided in deploy/)
cp deploy/systemd/streamlit-app.service /etc/systemd/system/streamlit-app.service
systemctl daemon-reload
systemctl enable --now streamlit-app.service

cp deploy/nginx/streamlit.conf /etc/nginx/conf.d/streamlit.conf
nginx -t
systemctl enable --now nginx

# 7) firewall
systemctl enable --now firewalld
firewall-cmd --permanent --add-service=http
firewall-cmd --permanent --add-service=https
firewall-cmd --reload

echo "Deployment steps finished. Check: systemctl status streamlit-app nginx" 
