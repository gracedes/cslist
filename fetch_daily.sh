#!/bin/sh
cd /app
exec /usr/local/bin/python manage.py shell -c "from web.data_collection import fetch_data; fetch_data(fetch_item_prices=True, pop_prices=True)"