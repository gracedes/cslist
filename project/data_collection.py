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

def scrape_price_overview(overwrite: bool = False):
    """ scrape the price overview for all items """
    client = httpx.Client(headers={'User-Agent': 'Mozilla/5.0'}, timeout=30.0)

    # open list of possible items:
    list_file = __file__.replace('data_collection.py', ITEM_LIST_PATH)
    all_items = json.loads(open(list_file).read())

    # add unknown items to the Item table:
    known = {item.market_hash_name: item for item in Item.objects.filter(item_type__in=WANTED_TYPES).only('id', 'market_hash_name')}
    pending = []
    for market_hash_name in all_items:
        if market_hash_name in known:
            item = known[market_hash_name]
        else:
            fields = parse_market_hash_name(market_hash_name)
            if fields is None:
                print(f"Skipping unsupported item: {market_hash_name}")
                continue
            item = Item.objects.create(market_hash_name=market_hash_name, collection='', **fields)
        pending.append(item)
    print(f'{len(pending)} skins in list, {len(pending) - len(known)} new')

    # construct list of items that need price updates:
    if overwrite:
        to_update = list(pending)
    else:
        already_fetched = set(PriceEntry.objects.values_list('item_id', flat=True))
        to_update = [item for item in pending if item.id not in already_fetched]
    print(f'fetching current prices for {len(to_update)} skins' + (' (overwrite)' if overwrite else ''))

    for i, item in enumerate(to_update, 1):
        data = None
        # attempt to fetch price overview:
        for attempt in range(5):
            try:
                resp = client.get(OVERVIEW_URL, params={
                    'appid': APPID, 'market_hash_name': item.market_hash_name,
                    'currency': 1, 'country': 'US'})
                print(f'response: {resp}')
                if resp.status_code in (403, 429) or 'json' not in resp.headers['content-type']:
                    raise httpx.HTTPError('rate limited')
                data = resp.json()
                break
            except Exception as e:
                print(f'  error on {item.market_hash_name}: {e}')
                wait = 5 * (2 ** attempt)
                print(f'  limited/error on {item.market_hash_name}, waiting {wait}s')
                time.sleep(wait)
        if data is None:
            print(f'  failed to fetch {item.market_hash_name} after 5 attempts, skipping...')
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
                    min_price=parse_money(data.get('lowest_price', '')),
                    median_price=parse_money(data.get('median_price', '')),
                    volume=parse_volume(data.get('volume', '')),
                )
            except ValueError:
                print(f'unparseable price for {item.market_hash_name}: {data}')
        
        print(f'[{i}/{len(to_fetch)}] {item.market_name}: '
              f'min={data.get("lowest_price")} median={data.get("median_price")}')
        time.sleep(3.5 + random.random())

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