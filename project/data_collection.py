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