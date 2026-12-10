# File: constants.py
# Author: Grace Desrochers (gracedes@bu.edu), 12/8/2026
# Descriptions: constants used in multiple places in the Django app
#               are defined here to avoid circular import issues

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
API_BASE_URL = 'https://api.skinstrack.com/v2'

WANTED_TYPES = ('weapon', 'knife', 'gloves')

IMAGE_HASH_URL = 'https://raw.githubusercontent.com/pricempire/cs2-images-hash/main/images.json'
IMAGE_CDN_BASE = 'https://community.cloudflare.steamstatic.com/economy/image/'

# plotly styling:
PLOTLY_FONT = dict(family='Inter, "Segoe UI", system-ui, sans-serif',
                   size=11, color='#8b9dc4')
PLOTLY_ACCENT = '#5b8cff'
UP_COLOR = '#45d483'    # matches --up in project.css
DOWN_COLOR = '#f76d8c'  # matches --down in project.css
# one hue per condition int, matching the price grid rows
CONDITION_COLORS = {
    4: '#45d483',  # Factory New
    3: '#4cc9f0',  # Well-Worn
    2: '#e8b45a',  # Field-Tested
    1: '#f76d8c',  # Battle-Scarred
    0: '#8b9dc4',  # Other
}