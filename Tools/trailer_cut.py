"""The trailer's edit. Everything reads this: trailer_sound.py (music and sounds) and trailer_make.py (pictures).
Each line: (what, seconds into it, seconds shown). Story shots come from film.py, plays from film_play.sh, cards are text on black.
The title is burning letters over one still picture of snow, from the shot S17_snow."""
FIGHT, BOSS = 4 * 60 / 140, 4 * 60 / 156  # one bar of the fight music, one of Santa's
CUT = [
    ("black", 0, .7),
    ("S01_village", .3, 3.9),
    ("card:EVERY YEAR, CHRISTMAS COMES EARLIER.", 0, 2.1),
    ("S02_elf", .3, 2.4),
    ("card:EVERY YEAR, HALLOWEEN GETS THROWN OUT.", 0, 2.2),
    ("S04_post", .5, 3.6),
    ("S05_wake", .4, 4.5),
    ("S06_gone", .4, 3.0),
    ("S07_dark", .1, 3.1),
    ("S12_last", 1.25, 3.15),
    ("card:NOT THIS YEAR.", 0, 1.7),
    ("S08_comes", .4, 3.4),
    ("S09_blade", .2, 2.1),
    ("play:fight", 0, 6 * FIGHT),
    ("S10_boss", .4, 3.5),
    ("S11_face", .4, 3.0),
    ("S14_run", .15, BOSS * .75),
    ("S15_charge", .15, BOSS * .75),
    ("S16_clash", .1, BOSS),
    ("title", 0, 6.0),
    ("black", 0, .8),
]
at, START = 0.0, {}
for what, _, long in CUT: START.setdefault(what, at); at += long
LENGTH = at
if __name__ == "__main__":
    for what, t in START.items(): print("%6.2f %s" % (t, what))
    print("%6.2f end" % LENGTH)
