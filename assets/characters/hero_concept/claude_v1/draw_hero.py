"""Hand-placed 32 px hero (work jacket), south-facing idle. 2026-11-19, reference ../ref_v2_workjacket.png.
Fills are given as spans; the outer outline is added automatically around every filled pixel."""
from PIL import Image

PAL = {
    "K": (27, 21, 18), "H": (38, 33, 31), "h": (66, 58, 54),
    "S": (224, 180, 140), "s": (184, 138, 102), "E": (27, 21, 18),
    "J": (166, 112, 46), "L": (196, 145, 72), "j": (118, 76, 34),
    "T": (216, 204, 180), "t": (176, 164, 140), "B": (58, 48, 42),
    "P": (74, 86, 112), "p": (52, 61, 82), "O": (107, 74, 50), "o": (74, 50, 34),
}


def draw():
    g = [[None] * 32 for _ in range(32)]

    def f(r, c0, c1, ch):
        for c in range(c0, c1 + 1):
            g[r][c] = ch

    # hair (one tuft on the right so it is not a symmetric helmet)
    f(1, 17, 18, "H")
    f(2, 13, 18, "H"); f(3, 12, 19, "H"); f(3, 14, 15, "h"); f(4, 12, 19, "H"); f(4, 14, 15, "S"); f(4, 17, 17, "S")
    # face
    f(5, 12, 19, "S"); f(5, 12, 12, "H"); f(5, 19, 19, "H"); f(5, 14, 14, "E"); f(5, 17, 17, "E")
    f(6, 12, 19, "S"); f(6, 12, 12, "s"); f(6, 19, 19, "s")
    f(7, 13, 18, "S"); f(7, 13, 13, "s"); f(7, 18, 18, "s"); f(7, 15, 16, "s")
    f(8, 14, 17, "s")
    # shoulders, then a slim torso: open jacket over a tee (2026-11-19 v1 looked stocky)
    f(9, 10, 21, "J"); f(9, 14, 17, "T"); f(9, 10, 11, "L"); f(9, 20, 21, "j")
    for r in range(10, 17):
        f(r, 12, 19, "J"); f(r, 12, 12, "L"); f(r, 13, 13, "j"); f(r, 14, 17, "T"); f(r, 17, 17, "t"); f(r, 18, 19, "j")
    f(14, 12, 12, "j")                       # pocket, left only
    f(17, 12, 19, "J"); f(17, 14, 17, "B"); f(17, 19, 19, "j")
    # arms: sleeves to the elbow, rolled cuff, bare forearm, hand
    for r in range(10, 12):
        f(r, 9, 10, "L"); f(r, 21, 22, "j")
    f(12, 9, 10, "T"); f(12, 21, 22, "t")
    for r in range(13, 18):
        f(r, 9, 10, "S"); f(r, 21, 22, "S"); f(r, 10, 10, "s"); f(r, 22, 22, "s")
    f(18, 9, 10, "S"); f(18, 21, 22, "s")
    # legs (longer than v1)
    for r in range(18, 23):
        f(r, 12, 19, "P"); f(r, 15, 16, "p"); f(r, 19, 19, "p")
    for r in range(23, 29):
        f(r, 12, 14, "P"); f(r, 17, 19, "P"); f(r, 14, 14, "p"); f(r, 19, 19, "p")
    # boots
    f(29, 11, 14, "O"); f(29, 17, 20, "O"); f(30, 11, 14, "o"); f(30, 17, 20, "o")

    out = [row[:] for row in g]
    for r in range(32):
        for c in range(32):
            if g[r][c] is None and any(0 <= r + dr < 32 and 0 <= c + dc < 32 and g[r + dr][c + dc] is not None
                                       for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[r][c] = "K"
    im = Image.new("RGBA", (32, 32))
    for r in range(32):
        for c in range(32):
            if out[r][c]:
                im.putpixel((c, r), PAL[out[r][c]] + (255,))
    return im


if __name__ == "__main__":
    from pathlib import Path
    here = Path(__file__).parent
    draw().save(here / "south.png")
    print("saved", here / "south.png")
