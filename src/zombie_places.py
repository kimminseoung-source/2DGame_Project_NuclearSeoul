"""Where the infected stand at the start, by zone (2026-11-29 사용자 가+나안,
docs/plans/2026-11-29_총소리_좀비배치.md). Kept apart from the map (assets/areas/<area>/area.json,
rebuilt by tools/map) because the map is about to be redrawn: after that only this table changes.

[시험] The alley zones below are a stand-in for the current map, not the final placement.

Each zone: (left, bottom, right, top) world px, how many, the share of each kind
("wander": strolls about its spot, "lying": on the ground until the hero comes near or a sound
reaches it, "idle": stands), and `reward`: (x, y, supply kind) laid beside a dangerous zone
(kinds as in area.SUPPLIES: "ammo", "can", "bandage"...). Empty for now - the slot is there."""

START_CLEAR = 380        # px round the hero's start where nobody is placed
SPREAD_TRIES = 30        # tries for an open spot per infected
MIN_APART = 28           # px between two placed infected

PLACES = {
    "alley": [
        {"name": "서쪽 큰길", "zone": (380, 460, 700, 760), "count": 3,
         "kinds": {"wander": 0.6, "idle": 0.2, "lying": 0.2}, "reward": []},
        {"name": "집 안", "zone": (400, 790, 750, 960), "count": 3,          # dark inside, ammo already there
         "kinds": {"lying": 0.7, "idle": 0.3}, "reward": []},
        {"name": "가운데 큰길", "zone": (700, 460, 1150, 760), "count": 5,
         "kinds": {"wander": 0.5, "idle": 0.2, "lying": 0.3}, "reward": []},
        {"name": "남쪽 골목", "zone": (400, 165, 1140, 220), "count": 4,
         "kinds": {"wander": 0.5, "lying": 0.5}, "reward": []},
        {"name": "동쪽 끝", "zone": (1100, 460, 1400, 700), "count": 5,       # dangerous: a reward slot
         "kinds": {"wander": 0.4, "idle": 0.3, "lying": 0.3}, "reward": []},
        {"name": "역 앞", "zone": (840, 20, 1140, 160), "count": 4,
         "kinds": {"wander": 0.3, "idle": 0.4, "lying": 0.3}, "reward": []},
    ],
}
