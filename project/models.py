# File: models.py
# Author: Grace Desrochers (gracedes@bu.edu), 12/2/2026
# Descriptions: models for an item, a price history 
# listing, a profile, and a watchlist

from django.db import models
from django.contrib.auth.models import User
from .constants import *
import plotly.graph_objects as go
from django.db.models import Count
from datetime import timedelta

class Item(models.Model):
    """ represents a single item with a unique name and type """
    name = models.TextField()                         # the name of the item
    item_type = models.TextField()                    # the item type (skin, sticker, etc)
    subtype = models.TextField(blank=True)            # the item subtype (weapon, holo/foil, etc)

    def __str__(self):
        """ return a string representation of an Item """
        return (f'{self.subtype} | ' if self.subtype != '' else f'{self.item_type} | ') + f'{self.name}'

    def get_image_url(self):
        """ 
        return the preview image url for this Item, preferring the
        highest condition normal variant
        """
        image_variant = ItemVariant.objects.filter(
            item=self, variant='', image_url__gt='').order_by('-condition').first()
        return image_variant.image_url if image_variant else 'https://p.kagi.com/proxy/No_Image_Available.jpg?c=9cn5Kxse4yD05EJkf6QML9dK4clUbdQ9Oq4d5gDoyHD2gI7u-C-WhJZ-uv4V1A8HUhtf-iy015_5Ris0Cz3fJQsbGGwHdqAjC209cXKwD40dwR1R3Qmr--BX3sg_IHDgCE1wBKIY_huFbp4RcfvK5gMiyWKKdSwh1CkFrEzwFEu1NJIxWugMyIyQAa12QklwzLCmrXIQyG-YswTrU9gmcg%3D%3D'
    
    def get_variants(self):
        """ get variants of this item from the ItemVariant table """
        return ItemVariant.objects.filter(item=self)
    
    def get_possible_variant(self):
        """
        get a list of possible variants for this Item
        Note: I'm going to use the traditional StatTrak and Souvenir differences
        and ignore the new custom Souvenir system which allows any Item to be a Souvenir
        """
        if ItemVariant.objects.filter(item=self, variant=VARIANTS[0]).exists():
            return VARIANTS[0]
        elif ItemVariant.objects.filter(item=self, variant=VARIANTS[1]).exists():
            return VARIANTS[1]
        else: return ''
    
    def get_possible_conditions(self):
        """
        return a string of ints of conditions that this item has variants in
        append 5 + int for possible variant (e.g. a skin with normal and StatTrak
        variants available only in FN, MW, and FT will return '273849'), 
        allowing me to then query it with conditions.contains() in views.py
        """
        conditions_string = ''
        special = self.get_possible_variant()
        for condition in INT_TO_CONDITION.keys():
            if ItemVariant.objects.filter(item=self, condition=condition).exists():
                conditions_string += str(condition)
            if special and ItemVariant.objects.filter(item=self, condition=condition, variant=special).exists():
                conditions_string += str(condition + 5)
        return conditions_string
    
    def get_price_table(self):
        """ return the latest price for each condition, for normal and special variants """
        normal_price = [PriceEntry.objects.filter(
            item_variant__item=self, item_variant__condition=i,
            item_variant__variant='').order_by('-timestamp').first()
            for i in range(5)]
        if not self.get_possible_variant():
            return [normal_price, []]
        special_price = [PriceEntry.objects.filter(
            item_variant__item=self, item_variant__condition=i,
            item_variant__variant=self.get_possible_variant()).order_by(
            '-timestamp').first()
            for i in range(5)]
        return [normal_price, special_price]

    def get_mini_price_graph_html(self):
        """ return a plotly price-history graph for this item's best
            available variant: the highest-condition variant with any
            recorded prices. Gloves and other atypical items may store
            their base series somewhere other than variant='', so we
            scan variants in order instead of assuming that layout.
            The y-axis is pinned to the data range with padding, the
            x-axis is padded so endpoints aren't clipped, and the line
            is colored by net movement. """
        prices = []
        series_label = 'Price history'
        flat_color = PLOTLY_ACCENT
        for row in ItemVariant.objects.filter(item=self).order_by('-condition', 'variant'):
            candidate = list(PriceEntry.objects.filter(item_variant=row).order_by('timestamp'))
            if candidate:
                prices = candidate
                series_label = row.variant or INT_TO_CONDITION.get(row.condition, series_label)
                flat_color = CONDITION_COLORS.get(row.condition, PLOTLY_ACCENT)
                break
        if not prices:
            return ''
        values = [p.price for p in prices]
        xs = [p.timestamp for p in prices]
        span = (xs[-1] - xs[0]).total_seconds()
        xpad = timedelta(seconds=span * 0.02) if span else timedelta(days=1)
        low, high = min(values), max(values)
        if high == low:
            # flat line: give it a fixed sliver of room so it's not a
            # degenerate zero-height axis
            pad = abs(low) * 0.05 or 1
        else:
            pad = (high - low) * 0.12
        yrange = [low - pad, high + pad]
        if len(values) >= 2:
            delta = values[-1] - values[0]
            if delta > 0:
                color = UP_COLOR
            elif delta < 0:
                color = DOWN_COLOR
            else:
                color = flat_color
        else:
            color = flat_color
        fill_color = _hex_to_rgba(color, 0.14)  # soft area glow under the line
        fig = go.Figure(go.Scatter(
            x=xs,
            y=values,
            mode='lines',
            name=series_label,
            line=dict(color=color, width=1.8),
            fill='tozeroy',
            fillcolor=fill_color,
            hovertemplate='$%{y:,.2f}<extra></extra>',
        ))
        fig.update_layout(
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',       # transparent: sits on the card
            font=PLOTLY_FONT,
            margin=dict(l=0, r=0, t=2, b=0),
            height=92,
            showlegend=False,
            xaxis=dict(
                showgrid=False, showline=False, showticklabels=False,
                zeroline=False, hoverformat='%b %d, %Y',
                range=[xs[0] - xpad, xs[-1] + xpad],
                fixedrange=True,
            ),
            yaxis=dict(
                showgrid=False, showline=False, showticklabels=False,
                zeroline=False,
                range=yrange,          # pinned to the data, padded
                fixedrange=True,       # keeps the padding; no panning
            ),
            hovermode='x',
            hoverlabel=dict(bgcolor='#101a2e', bordercolor=color,
                            font=dict(family='Inter, sans-serif', size=11,
                                      color='#f4f8ff')),
        )
        return fig.to_html(include_plotlyjs=False,
                           config={'responsive': True, 'displayModeBar': False,
                                   'displaylogo': False})

    def get_full_price_graph_html(self):
        """ return a plotly price-history graph of every available
            condition on the normal variant, overlaid, as an HTML fragment """
        fig = go.Figure()
        for condition in range(5):
            prices = PriceEntry.objects.filter(
                item_variant__item=self,
                item_variant__condition=condition,
                item_variant__variant='').order_by('timestamp')
            if prices:
                color = CONDITION_COLORS.get(condition, PLOTLY_ACCENT)
                fig.add_trace(go.Scatter(
                    x=[p.timestamp for p in prices],
                    y=[p.price for p in prices],
                    mode='lines',
                    name=INT_TO_CONDITION[condition],
                    line=dict(color=color, width=1.6),
                ))
        if not fig.data:
            return ''
        fig.update_layout(
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',       # transparent: sits on the card
            font=PLOTLY_FONT,
            margin=dict(l=58, r=16, t=38, b=28),
            height=340,
            showlegend=True,
            legend=dict(
                orientation='h', xanchor='left', x=0, yanchor='bottom', y=1.0,
                bgcolor='rgba(0,0,0,0)',
                font=dict(family='Inter, sans-serif', size=11, color='#8b9dc4'),
            ),
            xaxis=dict(
                showgrid=False, showline=False, zeroline=False,
                tickcolor='rgba(0,0,0,0)', hoverformat='%b %d, %Y',
            ),
            yaxis=dict(
                showgrid=True,
                gridcolor='rgba(141, 175, 255, 0.08)',   # faint horizontal grid only
                showline=False, zeroline=False,
                tickprefix='$', tickformat=',.2f',
                tickfont=dict(family='JetBrains Mono, monospace', size=10),
                fixedrange=True,
            ),
            hovermode='x unified',
            hoverlabel=dict(bgcolor='#101a2e',
                            bordercolor='rgba(141, 175, 255, 0.25)',
                            font=dict(family='Inter, sans-serif', size=12,
                                      color='#f4f8ff'),
                            namelength=14),
        )
        return fig.to_html(include_plotlyjs=False,
                           config={'responsive': True, 'displayModeBar': False,
                                   'displaylogo': False})

    def get_top_watchlists(self):
        """ returns the top 5 watchlists this item appears in """
        return Watchlist.objects.filter(
            is_private=False, listitemrelation__item=self) \
            .distinct() \
            .annotate(num_likes=Count('like', distinct=True)) \
            .order_by('-num_likes')[:5]

def _hex_to_rgba(hex_color, alpha):
    """ convert a #rrggbb color to an rgba() string with the given alpha """
    h = hex_color.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f'rgba({r}, {g}, {b}, {alpha})'

class ItemVariant(models.Model):
    """ represents a single item in a single variant and condition """
    item = models.ForeignKey(Item, on_delete=models.CASCADE)    # foreignkey to the parent Item
    variant = models.TextField(blank=True)                 # StatTrak, souvenir, slab, etc
    condition = models.IntegerField(null=True, blank=True) # [4, 3, 2, 1, 0] = [Factory New, Minimal Wear, Field-Tested, Well-Worn, Battle-Scarred]
    market_hash_name = models.TextField(unique=True)  # the unique market hash name of the item variant
    image_url = models.TextField(blank=True, default='')   # CDN url of this variant's preview image

    def __str__(self):
        """ return a string representation of an ItemVariant """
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
        """ return a string representation of a PriceEntry """
        strRows = [f'item: {self.item_variant.market_hash_name}']
        strRows.append(f'price: {self.price}')
        strRows.append(f'count: {self.count}')
        strRows.append(f'timestamp: {self.timestamp}')
        return '\n'.join(strRows)

class Profile(models.Model):
    """ a user's profile """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='project_profile')
    username = models.TextField()
    profile_picture = models.ImageField(blank=True)
    join_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """ string representation of a profile """
        strRows = [f'username: {self.username}']
        strRows.append(f'user: {self.user}')
        strRows.append(f'pfp url: {self.get_pfp_url()}')
        strRows.append(f'join date: {self.join_date}')
        return '\n'.join(strRows)

    def get_pfp_url(self) -> str:
        """ returns the url of the profile picture """
        if self.profile_picture: return self.profile_picture.url
        else: return 'https://cdn.pfps.gg/pfps/5797-default-blue.png'
    
    def get_watchlists(self):
        """ get the queryset of watchlists by this profile """
        return Watchlist.objects.filter(profile=self)

class Watchlist(models.Model):
    """ a user-created watchlist of items """
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE)
    name = models.TextField()
    is_private = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now=True)

    def __str__(self):
        """ string representation of a watchlist """
        strRows = [f'name: {self.name}']
        strRows.append(f'profile: {self.profile.username}')
        strRows.append(f'is private: {self.is_private}')
        strRows.append(f'items: {[item.name for item in self.get_items()]}')
        return '\n'.join(strRows)

    def get_items(self):
        """ returns the items in this watchlist """
        return Item.objects.filter(listitemrelation__watchlist=self)
    
    def get_num_likes(self):
        """ returns the number of likes on this watchlist """
        return Like.objects.filter(watchlist=self).count()
    
    def get_comments(self):
        """ get comments on this watchlist """
        return Comment.objects.filter(watchlist=self)
    
    def add_item(self, item):
        """ add an item to this watchlist if it isn't already in it """
        ListItemRelation.objects.get_or_create(watchlist=self, item=item)
    
    def remove_item(self, item):
        """ remove an item from this watchlist, touching nothing else """
        ListItemRelation.objects.filter(watchlist=self, item=item).delete()
    
    def get_preview_images(self):
        """ return the image urls of the first items in this watchlist
            (up to 4), skipping items that have no image """
        relations = self.listitemrelation_set.select_related('item') \
                                             .order_by('pk')[:4]
        images = []
        for relation in relations:
            image = relation.item.get_image_url
            if image:
                images.append(image)
        return images

class ListItemRelation(models.Model):
    """ a relation between a Watchlist and an Item """
    watchlist = models.ForeignKey(Watchlist, on_delete=models.CASCADE)
    item = models.ForeignKey(Item, on_delete=models.CASCADE) 

    def __str__(self):
        return f'{self.watchlist} contains item {self.item}'
    
    class Meta:
        unique_together = ('watchlist', 'item')

class Like(models.Model):
    """ a like on a watchlist """
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE)
    watchlist = models.ForeignKey(Watchlist, on_delete=models.CASCADE)

    def __str__(self):
        """ string representation of a like """
        return f'profile: {self.profile.username} | watchlist: {self.watchlist.name}'

    class Meta: 
        unique_together = ('profile', 'watchlist') 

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