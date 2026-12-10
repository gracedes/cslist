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