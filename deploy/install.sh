#!/bin/bash
set -euo pipefail

# Run as root after copying this project's backend and deploy folders.
# The MariaDB database and restricted account must already exist.
test "$(id -u)" = 0
test -f /etc/campus_task/api.env
test -f /opt/campus_task/backend/requirements.txt
test -f /etc/letsencrypt/live/to.puffria.com/fullchain.pem
test -f /etc/letsencrypt/live/to.puffria.com/privkey.pem

if ! id campus-task >/dev/null 2>&1; then
    useradd --system --no-create-home --shell /usr/sbin/nologin campus-task
fi
chown root:campus-task /etc/campus_task
chmod 0750 /etc/campus_task

if ! /usr/bin/python3 -m venv /opt/campus_task/venv; then
    apt-get update -qq
    NEEDRESTART_MODE=l DEBIAN_FRONTEND=noninteractive apt-get install -y python3-venv
    /usr/bin/python3 -m venv /opt/campus_task/venv
fi
/opt/campus_task/venv/bin/pip install -r /opt/campus_task/backend/requirements.txt
install -d -o root -g campus-task -m 0750 /etc/campus_task/tls
install -o root -g campus-task -m 0640 /etc/letsencrypt/live/to.puffria.com/fullchain.pem /etc/campus_task/tls/fullchain.pem
install -o root -g campus-task -m 0640 /etc/letsencrypt/live/to.puffria.com/privkey.pem /etc/campus_task/tls/privkey.pem
chmod 0600 /etc/campus_task/api.env
install -m 0644 /opt/campus_task/deploy/campus-task-api.service /etc/systemd/system/campus-task-api.service
install -m 0755 /opt/campus_task/deploy/renew-campus-cert.sh /etc/letsencrypt/renewal-hooks/deploy/campus-task-api.sh
systemctl daemon-reload
systemctl enable campus-task-api.service
systemctl restart campus-task-api.service
ufw allow 8443/tcp comment 'Campus Task API'
systemctl is-active campus-task-api.service
