# File: data_collection.py
# Author: Grace Desrochers (gracedes@bu.edu), 12/2/2026
# Descriptions: data collection functions for scraping 
# and parsing market data

import json
import random
import time
import httpx

from django.db import transaction
from .models import *

# market constants:
APPID = 730
OVERVIEW_URL = 'https://steamcommunity.com/market/priceoverview/'

# integer wear representations:
INT_TO_CONDITION = {
    4: "Factory New",
    3: "Minimal Wear",
    2: "Field-Tested",
    1: "Well-Worn",
    0: "Battle-Scarred"
}
CONDITION_TO_INT = {v: k for k, v in INT_TO_CONDITION.items()}
VARIANTS = ('StatTrak™', 'Souvenir')

ITEM_LIST_PATH = 'data/steam-market-ids/data/CS2/item_names.json'

WANTED_TYPES = ('weapon', 'knife', 'gloves')
MAX_REQUESTS = 5
SESSION_CAP = 6
MAX_RESTARTS = 3
SESSION_GAP_MIN = 45

def populate_item_table(overwrite: bool = False):
    """ populate the Item table with items from the item list """
    file = __file__.replace('data_collection.py', ITEM_LIST_PATH)
    all_items = json.loads(open(file).read())

    if overwrite:
        print(f'overwriting Item and ItemVariant tables')
        Item.objects.all().delete()
        ItemVariant.objects.all().delete()

    for market_hash_name in all_items:
        # if variant does not exist in the table:
        if not ItemVariant.objects.filter(market_hash_name=market_hash_name).exists():
            fields = parse_market_hash_name(market_hash_name)
            if fields is None:
                continue

            # create parent item if it doesn't exist yet, otherwise get existing one:
            if not Item.objects.filter(name=fields['name'], item_type=fields['item_type'], subtype=fields['subtype']).exists():
                item = Item.objects.create(name=fields['name'], item_type=fields['item_type'], subtype=fields['subtype'])
                print(f'\nitem:    {item}')
            else:
                item = Item.objects.get(name=fields['name'], item_type=fields['item_type'], subtype=fields['subtype'])

            # create variant:
            variant = ItemVariant.objects.create(item=item, variant=fields['variant'], condition=fields['condition'], market_hash_name=market_hash_name)
            print(f'variant: {variant}')

def scrape_price_overview(overwrite: bool = False):
    """ scrape the price overview for all items """
    client = httpx.Client(headers={'User-Agent': 'Mozilla/5.0'}, timeout=30.0)

    pending = list(ItemVariant.objects.all())
    known = {item.market_hash_name for item in pending if PriceEntry.objects.filter(item=item).exists()}
    print(f'{len(pending)} skins in list, {len(pending) - len(known)} new')

    # construct list of items that need price updates:
    if overwrite:
        remaining = list(pending)
    else:
        already_fetched = set(PriceEntry.objects.values_list('item_id', flat=True))
        remaining = [item for item in pending if item.id not in already_fetched]
    total = len(remaining)
    print(f'fetching current prices for {total} skins' + (' (overwrite)' if overwrite else ''))

    base_sleep = 5.0
    done = 0
    for restart in range(MAX_RESTARTS + 1):
        if restart:
            gap = random.randint(SESSION_GAP_MIN, SESSION_GAP_MIN * 2)
            print(f'session ended; sleeping {gap} min, restart {restart}/{MAX_RESTARTS}')
            time.sleep(gap * 60)
            client.close()
            client = httpx.Client(headers={'User-Agent': 'Mozilla/5.0'}, timeout=30.0)
            base_sleep = 5.0

        consecutive_429 = 0
        uncaught = []
        while remaining:
            item = remaining.pop(0)
            done += 1
            data = None
            # attempt to fetch price overview:
            for attempt in range(MAX_REQUESTS):
                try:
                    resp = client.get(OVERVIEW_URL, params={
                        'appid': APPID, 'market_hash_name': item.market_hash_name,
                        'currency': 1, 'country': 'US'})
                    #print(f'response: {resp}')
                    if resp.status_code == 429:
                        wait = parse_retry_after(resp.headers.get('Retry-After'))
                        wait = wait or 30 * (2 ** attempt)
                        base_sleep = min(base_sleep * 1.5, 30.0)
                        consecutive_429 += 1
                        print(f'  429 on {item.market_hash_name}, waiting {wait:.0f}s')
                        time.sleep(wait)
                    elif resp.status_code == 403:
                        print(f'  403 on {item.market_hash_name}, retrying after respawn')
                        break
                    elif resp.status_code == 200 and 'json' in resp.headers.get('content-type', ''):
                        data = resp.json()
                        consecutive_429 = 0
                        break
                except httpx.HTTPError as e:
                    print(f'  network error on {item.market_hash_name}: {e}, waiting 30s')
                    time.sleep(30)
            if remaining and consecutive_429 >= SESSION_CAP:
                uncaught.append(item)
                break
            if data is None:
                uncaught.append(item)
                continue
            if not data.get('success'):
                print(f'  failed to fetch {item.market_hash_name}, discarding...')
                continue

            # on successful response, replace existing entry with new data:
            with transaction.atomic():
                # atomic block rolls back the delete on an error
                PriceEntry.objects.filter(item=item).delete()
                try:
                    PriceEntry.objects.create(
                        item=item,
                        min_price=parse_price(data.get('lowest_price', '')),
                        median_price=parse_price(data.get('median_price', '')),
                        volume=parse_volume(data.get('volume', '')),
                    )
                except ValueError:
                    print(f'unparseable price for {item.market_hash_name}: {data}')

            print(f'[{done}/{total}] {item.market_hash_name}: '
                  f'min={data.get("lowest_price")} median={data.get("median_price")}')
            time.sleep(base_sleep + random.uniform(0, 1.0))
        remaining = remaining + uncaught

    if remaining:
        print(f'run exhausted; {len(remaining)} items left, re-run to pick up where this stopped')

def parse_market_hash_name(full_string: str):
    """ parse the market hash name of an item into its components """
    # get variant:
    variant = ''
    rest = full_string
    for v in VARIANTS:
        if full_string.startswith(v):       # if name has a variant:
            variant = v                     # set variant
            rest = full_string[len(v)+1:]   # trim variant and space
            break

    # get condition:
    condition = None
    for c in CONDITION_TO_INT.keys():
        if rest.endswith(f'({c})'):          # if name has a condition:
            condition = CONDITION_TO_INT[c]  # set condition
            rest = rest[:-(len(c)+3)]        # trim condition and parentheses
            break
    
    # get type and subtype:
    # TODO: fix vanilla knife handling and agents
    type_string, sep, name = rest.partition(' | ')
    if not type_string or not sep or not name:
        return None  # this item is not a weapon skin; it will be supported later

    if type_string.startswith('★'):
        item_type = 'gloves' if 'Gloves' in type_string else 'knife'
    elif condition is None:
        return None
    else:
        item_type = 'weapon'
    
    subtype = type_string.lstrip('★').strip()  # remove the star and whitespace

    return {
        'name': name,
        'item_type': item_type,
        'subtype': subtype,
        'variant': variant,
        'condition': condition
    }

def parse_price(s: str) -> float:
    """ strip price string and convert to float """
    s = s.replace('$', '').replace(',', '').strip()
    return float(s) if s else None

def parse_volume(s: str) -> int:
    """ strip volume string and convert to int """
    s = s.replace(',', '').strip()
    return int(s) if s else 0

def parse_retry_after(s):
    if not s:
        return None
    try:
        return max(1.0, float(s))
    except ValueError:
        pass
    try:
        from email.utils import parsedate_to_datetime
        from datetime import datetime, timezone
        delta = parsedate_to_datetime(s) - datetime.now(timezone.utc)
        return max(1.0, delta.total_seconds())
    except (TypeError, ValueError):
        return None