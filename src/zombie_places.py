"""Where the infected stand at the start, by zone (2026-11-29 사용자 가+나안,
docs/plans/2026-11-29_총소리_좀비배치.md). Kept apart from the map (assets/areas/<area>/area.json,
rebuilt by tools/map) because the map is about to be redrawn: after that only this table changes.

[시험] The alley zones below are a stand-in for the current map, not the final placement.

Each zone: (left, bottom, right, top) world px, how many, the share of each kind
("wander": strolls about its spot, "idle": stands; "lying" still works in
infected.py but is not placed: 2026-11-29 사용자 "굳이 누워있어야하나" - looked like the 15 s corpses), and `reward`: (x, y, supply kind) laid beside a dangerous zone
(kinds as in area.SUPPLIES: "ammo", "can", "bandage"...). Empty for now - the slot is there."""

START_CLEAR = 380        # px round the hero's start where nobody is placed
# 2026-12-01 사용자 "일반몬스터 원거리몬스터가 더 많이 나와야": counts x1.75 (24 -> 42), and about one in
# five placed beyond RANGED_CLEAR is a ranged spitter (not met in the first 20 s).
RANGED_SHARE = 0.28      # of those beyond RANGED_CLEAR (most are): ~1 in 5 of all placed (was 0)
RANGED_CLEAR = 700       # px from the hero's start
SPREAD_TRIES = 30        # tries for an open spot per infected
MIN_APART = 28           # px between two placed infected

PLACES = {
    "alley": [
        {"name": "서쪽 큰길", "zone": (380, 460, 700, 760), "count": 5,
         "kinds": {"wander": 0.7, "idle": 0.3}, "reward": []},
        {"name": "집 안", "zone": (400, 790, 750, 960), "count": 5,          # dark inside, ammo already there
         "kinds": {"idle": 0.6, "wander": 0.4}, "reward": []},
        {"name": "가운데 큰길", "zone": (700, 460, 1150, 760), "count": 9,
         "kinds": {"wander": 0.6, "idle": 0.4}, "reward": []},
        {"name": "남쪽 골목", "zone": (400, 165, 1140, 220), "count": 7,
         "kinds": {"wander": 0.7, "idle": 0.3}, "reward": []},
        {"name": "동쪽 끝", "zone": (1100, 460, 1400, 700), "count": 9,       # dangerous: a reward slot
         "kinds": {"wander": 0.5, "idle": 0.5}, "reward": []},
        {"name": "역 앞", "zone": (840, 20, 1140, 160), "count": 7,
         "kinds": {"wander": 0.4, "idle": 0.6}, "reward": []},
    ],
}
