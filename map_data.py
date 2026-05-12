# ============================================================
#  OhMyGoodness - map_data.py
#  World Map - Eldmoor Region
# ============================================================

MAP_W = 840
MAP_H = 1020
TILE = 20

WALKABLE = {"path", "floor", "tower"}
SOLID    = {"forest", "water", "void"}

REGIONS = [
    # -- FORESTS --
    {"id": "forest_nw", "type": "forest", "shape": "poly", "label": "Darkwood Forest", "sublabel": "Haunted Wilds",
     "coords": [20,20, 365,20, 365,48, 335,68, 335,238, 285,238, 285,148, 195,148, 195,98, 20,98]},
    {"id": "forest_ne1", "type": "forest", "shape": "rect", "label": "Ashveil Grove", "sublabel": "Cursed Trees",
     "coords": (432, 20, 158, 158)},
    {"id": "forest_ne2", "type": "forest", "shape": "rect", "label": "Mistpine Ridge", "sublabel": "",
     "coords": (650, 20, 170, 148)},
    {"id": "forest_w1", "type": "forest", "shape": "poly", "label": "Thornbriar Thicket", "sublabel": "",
     "coords": [20,292, 105,292, 105,352, 78,352, 78,490, 20,490]},
    {"id": "forest_w2", "type": "forest", "shape": "rect", "label": "", "sublabel": "",
     "coords": (20, 490, 80, 90)},

    # -- PATHS --
    {"id": "road_main", "type": "path", "shape": "rect", "label": "King's Road", "sublabel": "Main Thoroughfare",
     "coords": (20, 238, 800, 58)},
    {"id": "path_forest_gate", "type": "path", "shape": "rect", "label": "Forest Gate", "sublabel": "",
     "coords": (365, 20, 67, 238)},
    {"id": "path_east_ext", "type": "path", "shape": "rect", "label": "", "sublabel": "",
     "coords": (650, 148, 170, 148)},
    {"id": "path_left_vert", "type": "path", "shape": "rect", "label": "", "sublabel": "",
     "coords": (20, 296, 58, 360)},
    {"id": "path_left_horiz1", "type": "path", "shape": "rect", "label": "", "sublabel": "",
     "coords": (20, 355, 178, 54)},
    {"id": "path_left_horiz2", "type": "path", "shape": "rect", "label": "", "sublabel": "",
     "coords": (20, 640, 210, 54)},
    {"id": "path_central_horiz", "type": "path", "shape": "rect", "label": "", "sublabel": "",
     "coords": (305, 296, 215, 58)},
    {"id": "path_central_left", "type": "path", "shape": "rect", "label": "", "sublabel": "",
     "coords": (305, 354, 62, 130)},
    {"id": "path_central_right", "type": "path", "shape": "rect", "label": "", "sublabel": "",
     "coords": (455, 354, 62, 85)},
    {"id": "path_mid_horiz", "type": "path", "shape": "rect", "label": "", "sublabel": "",
     "coords": (115, 485, 190, 52)},
    {"id": "path_south_vert", "type": "path", "shape": "rect", "label": "", "sublabel": "",
     "coords": (270, 810, 62, 195)},

    # -- ROOMS / FLOORS --
    {"id": "room_guard_barracks", "type": "floor", "shape": "rect", "label": "Guard Barracks", "sublabel": "Respawn point",
     "coords": (115, 296, 190, 58)},
    {"id": "room_east_guardpost", "type": "floor", "shape": "rect", "label": "East Guardpost", "sublabel": "",
     "coords": (520, 296, 180, 58)},
    {"id": "room_supply_cache", "type": "floor", "shape": "rect", "label": "Supply Cache", "sublabel": "Loot room",
     "coords": (640, 238, 60, 58)},
    {"id": "room_lookout_post", "type": "floor", "shape": "rect", "label": "Lookout Post", "sublabel": "",
     "coords": (748, 238, 55, 58)},
    {"id": "room_armory", "type": "floor", "shape": "rect", "label": "Armory", "sublabel": "Weapon upgrades",
     "coords": (305, 480, 93, 105)},
    {"id": "room_throne_hall", "type": "floor", "shape": "rect", "label": "Throne Hall", "sublabel": "Boss arena",
     "coords": (434, 345, 168, 78)},
    {"id": "room_inner_court", "type": "floor", "shape": "rect", "label": "Inner Court", "sublabel": "",
     "coords": (434, 423, 90, 62)},
    {"id": "room_archive", "type": "floor", "shape": "rect", "label": "Archive Room", "sublabel": "Lore scrolls",
     "coords": (524, 355, 118, 130)},
    {"id": "room_sea_watch", "type": "floor", "shape": "rect", "label": "Sea Watch", "sublabel": "",
     "coords": (524, 485, 66, 60)},
    {"id": "room_chapel", "type": "floor", "shape": "rect", "label": "Chapel", "sublabel": "Healing zone",
     "coords": (305, 585, 93, 68)},
    {"id": "room_treasury", "type": "floor", "shape": "rect", "label": "Treasury", "sublabel": "Coins & gems",
     "coords": (640, 296, 88, 138)},
    {"id": "room_dungeon_east", "type": "floor", "shape": "rect", "label": "Dungeon East", "sublabel": "Enemy spawn",
     "coords": (728, 296, 92, 78)},
    {"id": "room_cellar", "type": "floor", "shape": "rect", "label": "Cellar", "sublabel": "",
     "coords": (115, 537, 85, 108)},
    {"id": "room_storage", "type": "floor", "shape": "rect", "label": "Storage", "sublabel": "",
     "coords": (270, 537, 90, 64)},
    {"id": "room_crypt", "type": "floor", "shape": "rect", "label": "Crypt", "sublabel": "Undead spawn",
     "coords": (115, 694, 95, 88)},
    {"id": "room_bone_chamber", "type": "floor", "shape": "rect", "label": "Bone Chamber", "sublabel": "",
     "coords": (270, 694, 85, 118)},
    {"id": "room_deep_vault", "type": "floor", "shape": "rect", "label": "Deep Vault", "sublabel": "Secret room",
     "coords": (270, 780, 118, 68)},
    {"id": "room_burial_chamber", "type": "floor", "shape": "rect", "label": "Burial Chamber", "sublabel": "",
     "coords": (115, 828, 155, 82)},
    {"id": "room_ghost_hollow", "type": "floor", "shape": "rect", "label": "Ghost Hollow", "sublabel": "Ghost boss lair",
     "coords": (332, 840, 82, 60)},
    {"id": "room_dark_passage", "type": "floor", "shape": "rect", "label": "Dark Passage", "sublabel": "",
     "coords": (200, 892, 135, 62)},
    {"id": "room_final_rest", "type": "floor", "shape": "rect", "label": "Final Rest", "sublabel": "End game zone",
     "coords": (335, 892, 80, 58)},

    # -- TOWER --
    {"id": "tower_watchtower", "type": "tower", "shape": "circ", "label": "The Watchtower",
     "sublabel": "Central Stronghold - Save point", "coords": (398, 445, 72)},

    # -- WATER --
    {"id": "water_grimshore", "type": "water", "shape": "poly", "label": "Grimshore Sea", "sublabel": "Haunted Waters",
     "coords": [592,480, 820,480, 820,1000, 592,1000, 592,800, 545,800, 545,700, 592,700]},
]

SPAWN_POINTS = {
    "player_start":   (398, 390),
    "tower_entrance": (398, 390),
    "road_west":      (60,  267),
    "road_east":      (790, 267),
    "forest_gate":    (398, 130),
    "barracks":       (210, 325),
    "throne_hall":    (518, 384),
    "crypt":          (162, 738),
    "ghost_hollow":   (373, 870),
    "final_rest":     (375, 921),
}

CONNECTIONS = [
    ("road_main", "room_guard_barracks"),
    ("road_main", "room_east_guardpost"),
    ("road_main", "path_central_horiz"),
    ("path_central_horiz", "room_throne_hall"),
    ("path_central_horiz", "room_guard_barracks"),
    ("path_central_left", "room_armory"),
    ("path_central_right", "room_inner_court"),
    ("room_throne_hall", "tower_watchtower"),
    ("room_throne_hall", "room_archive"),
    ("room_inner_court", "tower_watchtower"),
    ("room_armory", "room_chapel"),
    ("room_east_guardpost", "room_archive"),
    ("room_east_guardpost", "room_treasury"),
    ("room_treasury", "room_dungeon_east"),
    ("room_supply_cache", "room_lookout_post"),
    ("path_mid_horiz", "room_cellar"),
    ("path_mid_horiz", "room_storage"),
    ("path_left_horiz2", "room_crypt"),
    ("path_left_horiz2", "room_bone_chamber"),
    ("room_bone_chamber", "room_deep_vault"),
    ("room_deep_vault", "room_ghost_hollow"),
    ("room_burial_chamber", "room_dark_passage"),
    ("room_dark_passage", "room_final_rest"),
    ("path_forest_gate", "road_main"),
]

SPECIAL_ZONES = {
    "tower_watchtower":  {"event": "save_point",  "message": "Watchtower - checkpoint!"},
    "room_chapel":       {"event": "heal",         "message": "You feel restored..."},
    "room_ghost_hollow": {"event": "boss_fight",   "message": "The Ghost Boss awakens!"},
    "room_final_rest":   {"event": "end_game",     "message": "You have reached the Final Rest."},
    "room_throne_hall":  {"event": "boss_fight",   "message": "The Throne Guardian blocks your path!"},
    "room_treasury":     {"event": "loot",         "message": "Gold coins everywhere!"},
    "room_supply_cache": {"event": "loot",         "message": "You found supplies!"},
    "room_deep_vault":   {"event": "secret",       "message": "A hidden passage..."},
}

# ---- Helper functions ----

def _point_in_poly(px, py, pts):
    inside = False
    n = len(pts) // 2
    j = n - 1
    for i in range(n):
        xi, yi = pts[i*2], pts[i*2+1]
        xj, yj = pts[j*2], pts[j*2+1]
        if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


def point_in_region(region, px, py):
    shape = region["shape"]
    c = region["coords"]
    if shape == "rect":
        x, y, w, h = c
        return x <= px <= x + w and y <= py <= y + h
    elif shape == "circ":
        cx, cy, r = c
        return (px - cx) ** 2 + (py - cy) ** 2 <= r * r
    elif shape == "poly":
        return _point_in_poly(px, py, c)
    return False


def get_region_at(px, py):
    for region in reversed(REGIONS):
        if point_in_region(region, px, py):
            return region
    return None


def get_region_by_id(region_id):
    for region in REGIONS:
        if region["id"] == region_id:
            return region
    return None


def is_walkable(px, py):
    region = get_region_at(px, py)
    if region is None:
        return False
    return region["type"] in WALKABLE


def get_region_center(region):
    shape = region["shape"]
    c = region["coords"]
    if shape == "rect":
        x, y, w, h = c
        return (x + w // 2, y + h // 2)
    elif shape == "circ":
        return (c[0], c[1])
    elif shape == "poly":
        xs = c[0::2]
        ys = c[1::2]
        return (sum(xs) // len(xs), sum(ys) // len(ys))


if __name__ == "__main__":
    print(f"Map size: {MAP_W} x {MAP_H}")
    print(f"Regions: {len(REGIONS)}")
