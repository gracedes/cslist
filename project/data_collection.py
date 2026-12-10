# File: data_collection.py
# Author: Grace Desrochers (gracedes@bu.edu), 12/2/2026
# Descriptions: data collection functions for scraping 
# and parsing market data

import json

from django.db import transaction
from django.conf import settings
from .models import *
from .constants import *

# httpx fallback for cs-webapps compatibility while still keeping httpx for my own machine
try:
    import httpx
    def get(url, headers=None, **kw):
        return httpx.get(url, headers=headers, **kw)
except ModuleNotFoundError:
    import requests
    def get(url, headers=None, **kw):
        return requests.get(url, headers=headers, **kw)


def fetch_data(pop_items: bool = False, 
               overwrite_items: bool = False,
               fetch_images: bool = False,
               pop_images: bool = False,
               fetch_item_prices: bool = False,
               fetch_sticker_prices: bool = False,
               pop_prices: bool = False):
    """ 
    multi-use data fetching script
    only calls the API if needed to reduce requests while testing
    """
    if pop_items:
        # repopulate the item tables from the list of items
        populate_item_table(overwrite=overwrite_items)

    if fetch_images:
        fetch_image_data()
    if pop_images:
        populate_image_table()

    if fetch_item_prices:
        # re-fetch the price data for all items and save to json
        fetch_price_data("items")
    if fetch_sticker_prices:
        # re-fetch the price data for all stickers and save to json
        fetch_price_data("stickers")
    
    if pop_prices or fetch_item_prices or fetch_sticker_prices:
        # update price data tables from the json files:
        # only overwrite on new data fetch
        populate_price_table()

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

def populate_price_table():
    """
    populate the PriceEntry table with the latest price data from the json files
    """
    for item_category in ['items']: # TODO: add sticker support later
        file = __file__.replace('data_collection.py', f'data/{item_category[:-1]}_prices.json')
        prices = json.loads(open(file).read())

        for item in prices['items']:
            # for now just get skins, ignore other items
            if item['type'] not in ['skin']:
                continue
            
            # get the model fields from the json file
            market_hash_name = item['market_hash_name'].replace('\u2122', '™').replace('\u2605', '★')  # replace unicode with ascii
            fields = parse_market_hash_name(market_hash_name)
            if fields is None:
                print(f'could not parse market hash name: {market_hash_name}')
                continue
            price = item['prices'][0]['price']
            count = item['prices'][0]['count']
            timestamp = item['prices'][0]['updated_at']    # this is a string but django can auto-parse it

            # create the object with its item_variant foreignkey
            item_variant = ItemVariant.objects.filter(market_hash_name=market_hash_name).first()
            if PriceEntry.objects.filter(item_variant=item_variant, timestamp=timestamp).exists():
                # if overwriting, move the existing price entry to the history table first
                print(f'price entry already exists for {item_variant} at timestamp {timestamp}')
            elif item_variant is not None:
                # if the foreignkey exists, update or create the price entry:
                PriceEntry.objects.create(item_variant=item_variant, price=price, count=count, timestamp=timestamp)
                print(f'updated price entry for {item_variant} at timestamp={timestamp}')
            else:
                print(f'could not find item_variant for market hash name: {market_hash_name}')

def fetch_image_data():
    """
    fetch the pricempire image hash json and save it to a local file
    """
    response = get(IMAGE_HASH_URL, follow_redirects=True)
    if response.status_code != 200:
        print(f'Error: could not fetch image hash json from {IMAGE_HASH_URL}')
    else:
        with open(__file__.replace('data_collection.py', 'data/images.json'), 'w') as file:
            file.write(response.text)

def populate_image_table():
    """
    populate the image_url field of each ItemVariant from the local image hash json
    """
    file = __file__.replace('data_collection.py', 'data/images.json')
    images = json.loads(open(file).read())

    updated, missing = 0, []
    for variant in ItemVariant.objects.all():
        hash_value = images.get(variant.market_hash_name)
        if hash_value:
            variant.image_url = f'{IMAGE_CDN_BASE}{hash_value}'
            variant.save(update_fields=['image_url'])
            updated += 1
        else:
            missing.append(variant.market_hash_name)
    print(f'updated image urls for {updated} variants')
    for name in missing:
        print(f'image hash not found for: {name}')

def fetch_price_data(item_type: str):
    """ 
    get the latest price data for all {item_type} and save as a json 
    API supports item_types 'items' and 'stickers'
    """
    response = get(f'{API_BASE_URL}/free/{item_type}',
                         headers={'X-API-KEY': settings.SKINSTRACK_API_KEY})

    if response.status_code != 200:
        print(f'API Error: {response.json()}')
    else:
        # write the data to a local file to save
        with open(__file__.replace('data_collection.py', f'data/{item_type[:-1]}_prices.json'), 'w') as file:
            json.dump(response.json(), file, indent=4)

def merge_price_history():
    """ util to merge the PriceEntry and PriceHistoryEntry tables into one """
    for price_history in PriceHistoryEntry.objects.all():
        if not PriceEntry.objects.filter(item_variant=price_history.item_variant, timestamp=price_history.timestamp).exists():
            PriceEntry.objects.create(item_variant=price_history.item_variant, price=price_history.price, count=price_history.count, timestamp=price_history.timestamp)
            print(f'moved price history entry for {price_history.item_variant} to PriceEntry table')
        PriceHistoryEntry.objects.filter(id=price_history.id).delete()

def parse_market_hash_name(full_string: str):
    """ parse the market hash name of an item into its components """
    # get variant:
    variant = ''
    rest = full_string
    starred = rest.startswith('★ ')     # knives and gloves are prefixed with '★ '
    if starred:
        rest = rest[2:]                 # trim star and space
    for v in VARIANTS:
        if rest.startswith(v):          # if name has a variant:
            variant = v                 # set variant
            rest = rest[len(v)+1:]      # trim variant and space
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

    if starred:
        item_type = 'gloves' if 'Gloves' in type_string else 'knife'
    elif condition is None:
        return None
    else:
        item_type = 'weapon'

    return {
        'name': name,
        'item_type': item_type,
        'subtype': type_string,
        'variant': variant,
        'condition': condition
    }

def migrate_stattrak_knives():
    """ merge StatTrak knife items made by the old parser (whose subtype
        carried the prefix) into their normal counterpart, preserving
        price history and watchlist rows """
    with transaction.atomic():
        merged = 0
        for orphan in Item.objects.filter(subtype__startswith='StatTrak™ '):
            target = Item.objects.filter(
                item_type=orphan.item_type,
                subtype=orphan.subtype.removeprefix('StatTrak™ ')).first()
            if target is None:
                print(f'no counterpart found for {orphan}')
                continue
            # watchlist memberships: keep one row per (watchlist, target)
            for relation in ListItemRelation.objects.filter(item=orphan):
                if ListItemRelation.objects.filter(
                        watchlist=relation.watchlist,
                        item=target).exists():
                    relation.delete()     # duplicate membership
                else:
                    relation.item = target
                    relation.save(update_fields=['item'])
            for variant in ItemVariant.objects.filter(item=orphan):
                # 1. does some other row already claim this exact name?
                twin = ItemVariant.objects.exclude(item=orphan).filter(
                    market_hash_name=variant.market_hash_name).first()
                # 2. does the target already have a twin for this position?
                if twin is None:
                    twin = ItemVariant.objects.filter(
                        item=target, variant='StatTrak™',
                        condition=variant.condition).first()
                if twin is None:
                    # 3. no twin anywhere: repoint this row in place.
                    # its pk, market_hash_name, and PriceEntry rows are
                    # all preserved, and no new row is inserted, so the
                    # unique constraint on market_hash_name cannot fire.
                    variant.item = target
                    variant.variant = 'StatTrak™'
                    variant.save(update_fields=['item', 'variant'])
                else:
                    # a real twin exists: merge the price history into it
                    PriceEntry.objects.filter(item_variant=variant).update(
                        item_variant=twin)
                    if not twin.image_url and variant.image_url:
                        twin.image_url = variant.image_url
                        twin.save(update_fields=['image_url'])
                    variant.delete()
            orphan.delete()
            merged += 1
        print(f'merged {merged} StatTrak knife items')