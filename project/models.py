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
        strRows = [(f'{self.subtype} | ' if self.subtype != '' else f'{self.item_type} | ')
                   + f'{self.name}']
        return strRows[0]

class ItemVariant(models.Model):
    """ represents a single item in a single variant and condition """
    # TODO: add image url field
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
        return self.market_hash_name

    def get_latest_price(self):
        """ returns the latest price entry for this item variant """
        return PriceEntry.objects.filter(item_variant=self).order_by('-timestamp').first()
    
    def get_price_history(self):
        """ returns the price history entries for this item variant """
        return PriceHistoryEntry.objects.filter(item_variant=self).order_by('-timestamp')

class PriceEntry(models.Model):
    """ the latest listing price for an item """
    item_variant = models.ForeignKey(ItemVariant, on_delete=models.CASCADE)    # foreignkey to the parent ItemVariant
    price = models.FloatField()     # the price of the item
    count = models.IntegerField()  # the number listed
    timestamp = models.DateTimeField()  # the time this price was recorded

    def __str__(self):
        """ return a string represendation of a PriceEntry """
        strRows = [f'item: {self.item_variant.market_hash_name}']
        strRows.append(f'price: {self.price}')
        strRows.append(f'count: {self.count}')
        strRows.append(f'timestamp: {self.timestamp}')
        return '\n'.join(strRows)

class PriceHistoryEntry(models.Model):
    """ represents a single price history entry for an item """
    # TODO: merge price entry models
    item_variant = models.ForeignKey(ItemVariant, on_delete=models.CASCADE)
    price = models.FloatField()         # the price of the item
    count = models.IntegerField()      # the volume sold
    timestamp = models.DateTimeField()  # the time this price was recorded

    def __str__(self):
        """ return a string represendation of a PriceHistoryEntry """
        strRows = [f'item: {self.item_variant.market_hash_name}']
        strRows.append(f'price: {self.price}')
        strRows.append(f'count: {self.count}')
        strRows.append(f'timestamp: {self.timestamp}')
        return '\n'.join(strRows)

class Profile(models.Model):
    """ a user's profile """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='project')
    username = models.TextField()
    profile_picture = models.ImageField(blank=True)
    join_date = models.DateTimeField(auto_now=True)

    def __str__(self):
        """ string representation of a profile """
        strRows = [f'username: {self.username}']
        strRows.append(f'user: {self.user}')
        strRows.append(f'pfp url: {self.profile_picture.url}')
        strRows.append(f'join date: {self.join_date}')
        return '\n'.join(strRows)

    def get_pfp_url(self) -> str:
        """ returns the url of the profile picture """
        if self.profile_picture != None: return self.profile_picture.url
        else: return 'https://cdn.pfps.gg/pfps/5797-default-blue.png'
    
    # TODO: get_watchlists function

class Watchlist(models.Model):
    """ a user-created watchlist of items """
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE)
    name = models.TextField()
    is_private = models.BooleanField(default=False)
    items = models.ManyToManyField(Item, blank=True)

    def __str__(self):
        """ string representation of a watchlist """
        strRows = [f'name: {self.name}']
        strRows.append(f'profile: {self.profile.username}')
        strRows.append(f'is private: {self.is_private}')
        strRows.append(f'items: {[item.name for item in self.items.all()]}')
        return '\n'.join(strRows)

class Like(models.Model):
    """ a like on a watchlist """
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE)
    watchlist = models.ForeignKey(Watchlist, on_delete=models.CASCADE)

    def __str__(self):
        """ string representation of a like """
        return f'profile: {self.profile.username} | watchlist: {self.watchlist.name}'

class Comment(models.Model):
    """ a comment on a watchlist """
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE)
    watchlist = models.ForeignKey(Watchlist, on_delete=models.CASCADE)
    text = models.TextField()
    timestamp = models.DateTimeField(auto_now=True)

    def __str__(self):
        """ string representation of a comment """
        strRows = [f'profile: {self.profile.username}']
        strRows.append(f'watchlist: {self.watchlist.name}')
        strRows.append(f'text: {self.text}')
        strRows.append(f'timestamp: {self.timestamp}')
        return '\n'.join(strRows)