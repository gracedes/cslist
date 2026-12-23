#!/bin/sh
python manage.py migrate
echo "scheduler ready, waiting for 04:00"
exec /usr/sbin/cron -f