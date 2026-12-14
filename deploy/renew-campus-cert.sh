#!/bin/sh
set -eu

# Only update this project's certificate copy when the existing certificate renews.
if [ "${RENEWED_LINEAGE:-}" != "/etc/letsencrypt/live/to.puffria.com" ]; then
    exit 0
fi
install -o root -g campus-task -m 0640 "$RENEWED_LINEAGE/fullchain.pem" /etc/campus_task/tls/fullchain.pem
install -o root -g campus-task -m 0640 "$RENEWED_LINEAGE/privkey.pem" /etc/campus_task/tls/privkey.pem
systemctl try-restart campus-task-api.service
