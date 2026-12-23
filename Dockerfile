FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends cron \
    && rm -rf /var/lib/apt/lists/*

COPY Pipfile Pipfile.lock ./
RUN pip install --no-cache-dir pipenv \
    && pipenv install --system --deploy

COPY . .
COPY crontab /etc/cron.d/daily_fetch
RUN chmod 0644 /etc/cron.d/daily_fetch \
    && chmod +x /app/fetch_daily.sh /app/scheduler.sh