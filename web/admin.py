from django.contrib import admin
from .models import *

admin.site.register(Item)
admin.site.register(ItemVariant)
admin.site.register(PriceEntry)

admin.site.register(Profile)
admin.site.register(Watchlist)
admin.site.register(ListItemRelation)
admin.site.register(Like)
admin.site.register(Comment)