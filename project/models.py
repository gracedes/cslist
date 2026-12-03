# File: models.py
# Author: Grace Desrochers (gracedes@bu.edu), 12/2/2026
# Descriptions: models for an item, a price history 
# listing, a profile, and a watchlist

from django.db import models
from django.contrib.auth.models import User

INT_TO_CONDITION = {
    4: "Factory New",
    3: "Minimal Wear",
    2: "Field-Tested",
    1: "Well-Worn",
    0: "Battle-Scarred"
}

class Item(models.Model):
    """ represents a single item with a unique name and type """
    name = models.TextField()                         # the name of the item
    item_type = models.TextField()                    # the item type (skin, sticker, etc)
    subtype = models.TextField(blank=True)            # the item subtype (weapon, holo/foil, etc)

    def __str__(self):
        """ return a string represendation of an Item """
        strRows = [(f'{self.variant} ' if self.variant != '' else '') 
                   + (f'{self.subtype} | ' if self.subtype != '' else '')
                   + f'{self.name}']
        strRows.append(f'{self.item_type}')
        strRows.append(f'condition: {INT_TO_CONDITION.get(self.condition, "N/A")}' if self.condition != None else 'condition: N/A')
        strRows.append(f'collection: {self.collection}')
        return '\n'.join(strRows)

class ItemVariant(models.Model):
    """ represents a single item in a single variant and condition """
    item = models.ForeignKey(Item, on_delete=models.CASCADE)    # foreignkey to the parent Item
    variant = models.TextField(blank=True)                 # StatTrak, souvenir, slab, etc
    condition = models.IntegerField(null=True, blank=True) # [0, 1, 2, 3, 4] = [Factory New, Minimal Wear, Field-Tested, Well-Worn, Battle-Scarred]
    market_hash_name = models.TextField(unique=True)  # the unique market hash name of the item variant

    def __str__(self):
        """ return a string represendation of an ItemVariant """
        strRows = [f'parent item: {self.item.name}']
        strRows.append(f'variant: {self.variant}')
        strRows.append(f'condition: {INT_TO_CONDITION.get(self.condition, "N/A")}' if self.condition != None else 'condition: N/A')
        strRows.append(f'market_hash_name: {self.market_hash_name}')
        return '\n'.join(strRows)

class PriceEntry(models.Model):
    """ the latest listing price for an item """
    item = models.ForeignKey(Item, on_delete=models.CASCADE)
    min_price = models.FloatField()     # the price of the item
    median_price = models.FloatField()  # the median price of the item
    volume = models.IntegerField()      # the volume sold
    timestamp = models.DateTimeField(auto_now=True)  # the time this price was recorded

    def __str__(self):
        """ return a string represendation of a PriceEntry """
        strRows = [f'item: {self.item.name}']
        strRows.append(f'min_price: {self.min_price}')
        strRows.append(f'median_price: {self.median_price}')
        strRows.append(f'volume: {self.volume}')
        strRows.append(f'timestamp: {self.timestamp}')
        return '\n'.join(strRows)

class PriceHistoryEntry(models.Model):
    """ represents a single price history entry for an item """
    item = models.ForeignKey(Item, on_delete=models.CASCADE)
    price = models.FloatField()         # the price of the item
    volume = models.IntegerField()      # the volume sold
    timestamp = models.DateTimeField()  # the time this price was recorded

    def __str__(self):
        """ return a string represendation of a PriceHistoryEntry """
        strRows = [f'item: {self.item.name}']
        strRows.append(f'price: {self.price}')
        strRows.append(f'volume: {self.volume}')
        strRows.append(f'timestamp: {self.timestamp}')
        return '\n'.join(strRows)