"""Checks the game without a Pager. Run: python tools/test_game.py [folder for screenshots]"""
import math
import os
import random
import sys
import time

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(REPO, "library", "user", "games", "PwnTheBunker", "game"))
sys.dont_write_bytecode = True

import game as g
from gfx import Surface

SHOTS = sys.argv[1] if len(sys.argv) > 1 else None


class Player:
    """Runs the game like the Pager does: presses buttons, keeps a copy of the screen."""

    def __init__(self):
        self.game, self.screen, self.last, self.heard = g.Game(1, 99), Surface(480, 222), 0, set()

    def step(self, held, draw=False):
        self.heard.update(self.game.update(held, held & ~self.last))
        assert len(self.game.note) <= 33, "too wide for the view: " + self.game.note
        self.last = held
        if draw:
            self.picture()

    def picture(self):
        for col, px in self.game.draw():
            assert len(px) % 444 == 0 and col * 444 + len(px) <= len(self.screen.buf)
            self.screen.buf[col * 444:col * 444 + len(px)] = px
        assert len(self.screen.buf) == 480 * 222 * 2

    def shot(self, name):
        self.game.dirty, self.game.panel_shown = True, None
        self.picture()
        if SHOTS:
            self.screen.save_png(os.path.join(SHOTS, "%d %s.png" % (self.game.number + 1, name)), 2)

    def tap(self, key):
        self.step(key)
        self.step(0)

    def face(self, x, y):
        """Buttons to turn toward a point, and how far off we are."""
        G = self.game
        off = (math.atan2(y - G.y, x - G.x) - G.angle + math.pi) % math.tau - math.pi
        return (g.RIGHT if off > 0 else g.LEFT) if abs(off) > 0.05 else 0, abs(off)


class Bot(Player):
    """Finishes a level with nothing but the buttons. Stops to shoot at whatever it can see."""

    def __init__(self, secret, reaction=0, misses=0.0, seed=1, level=0, skill=g.NORMAL):
        super().__init__()
        self.taken, self.n, self.reaction, self.seen_for = set(), 0, reaction, 0
        self.misses, self.rnd, self.rest, self.harm = misses, random.Random(seed), 0, 0
        self.game.seed = seed * 7919
        self.level = level
        while self.game.chosen != level:
            self.tap(g.RIGHT if self.game.chosen < level else g.LEFT)
        self.shot("title")
        self.tap(g.A)
        while self.game.skill != skill:
            self.tap(g.DOWN if self.game.skill < skill else g.UP)
        self.shot("difficulty")
        self.tap(g.A)
        self.photo("start")
        wanted = {
            "k": lambda: self.item("k"), "q": lambda: self.item("q"),
            "cage": lambda: self.game.cage and self.cell_at(*self.game.cage),
            "jam": lambda: next((self.cell_at(j.x, j.y) for j in self.game.jammers if self.game.goal()[1] == "SHUT DOWN THE JAMMER"
                                 and j.state != "down" and math.hypot(j.x - 22.5, j.y - 6.5) < 10), None),
            "blast": lambda: next((c for c in self.game.locked if self.game.grid[c] == g.BLAST), None),
            "secret": lambda: next((i for i, kind in enumerate(self.game.grid) if kind in g.LOOSE_WALLS), None),
            "boss": lambda: self.game.cell(self.game.boss) if self.game.mode != "clear" else None,
            "exit": lambda: self.game.grid.index(g.EXIT) if self.game.mode != "clear" else None}
        for goal, *_ in g.LEVELS[level].goals:          # the same list the pause screen shows
            if goal == g.LEVELS[level].goals[-1][0] and secret:
                self.want("secret", wanted["secret"])
            if goal != "exit":
                assert self.game.level.goals[[w[0] for w in self.game.level.goals].index(goal)][1:] == tuple(self.game.goal()), goal
            self.want(goal, wanted[goal])
        assert self.game.mode == "clear", self.game.mode
        self.shot("clear")

    def photo(self, name):
        if name not in self.taken:
            self.taken.add(name)
            self.shot(name)

    def cell_at(self, x, y):
        return int(y) * self.game.across + int(x)

    def item(self, kind):
        return next((self.cell_at(x, y) for x, y, k in self.game.items if k == kind), None)

    def target(self):
        G = self.game
        b = G.boss
        if b and b.marked and b.state != "down" and math.hypot(b.x - G.x, b.y - G.y) < 9 and G.clear_line(G, b):
            return b
        seen = [f for f in G.foes + G.jammers if f.state != "down" and not (f is b and b.shield) and math.hypot(f.x - G.x, f.y - G.y) < 9 and G.clear_line(G, f)]
        return min(seen, key=lambda f: math.hypot(f.x - G.x, f.y - G.y)) if seen else None

    def want(self, name, where):
        G = self.game
        limit = self.n + 30 * (600 if name == "boss" else 180)
        while True:
            goal = where()
            if goal is None:
                return self.photo("after " + name)
            self.n += 1
            assert self.n < limit, "stuck on the way to %s at %.1f, %.1f" % (name, G.x, G.y)
            if G.mode == "over":
                self.photo("over")
                for _ in range(30):
                    self.step(0)
                self.tap(g.A)
                continue
            foe = self.target()
            self.seen_for = self.seen_for + 1 if foe else 0
            self.rest -= 1
            before = G.life
            if not foe and G.life < 60 and name != "blast":
                reach = G.steps_from(G.cell(G))
                kits = [c for c in (self.cell_at(x, y) for x, y, k in G.items if k == "+") if c in reach]
                goal = min(kits, key=reach.get) if kits else goal
            if G.charge < 1 and G.jammed:                   # nothing to shoot with: switch the nearest antenna off by hand
                j = min((j for j in G.jammers if j.state != "down"), key=lambda j: math.hypot(j.x - G.x, j.y - G.y))
                keys = self.walk(self.cell_at(j.x, j.y))
                if math.hypot(j.x - G.x, j.y - G.y) < 1.2:
                    keys = self.face(j.x, j.y)[0] | (g.A if self.n % 8 == 0 else 0)
                self.step(keys, self.n % 3 == 0)
                self.harm += max(0, before - G.life)
                continue
            keys = self.duel(foe) if G.boss and G.boss.state not in ("wait", "down") else None
            if keys is not None:
                self.step(keys, self.n % 3 == 0)
                self.harm += max(0, before - G.life)
                continue
            if foe and self.seen_for > self.reaction:
                keys, off = self.face(foe.x, foe.y)
                far = math.hypot(foe.x - G.x, foe.y - G.y)
                if off < 0.1 and self.rest <= 0:
                    if far < 4:
                        self.photo("%s %s" % (type(foe).__name__, foe.state))
                    if self.misses and self.rnd.random() < self.misses:
                        self.rest = 14                  # a wasted shot
                    elif G.gun <= 0 and not self.last & g.A:
                        keys |= g.A
                        self.rest = self.reaction // 2
                self.step(keys, self.n % 3 == 0)
                self.harm += max(0, before - G.life)
                continue
            if any(.3 < v < .6 for v in G.doors.values()):
                self.photo("door")
            self.step(self.walk(goal), self.n % 3 == 0)
            self.harm += max(0, before - G.life)

    def duel(self, foe):
        """What to press in the fight with Evil Twin, or None to shoot and walk as usual."""
        G, b = self.game, self.game.boss
        self.photo("twin part %d %s" % (b.part, b.state))
        if b.state == "charge" and not G.shell and b.clock < 1.6 * G.slow_aim - self.reaction / 30:
            return self.hide()
        if foe or not b.shield:
            return None
        if G.antenna in G.jammers and G.antenna.state != "down":
            return self.walk(G.cell(G.antenna))
        if G.shark:
            return 0
        if G.shark_rest > 0:
            return self.hide()
        if G.clear_line(G, b) and math.hypot(b.x - G.x, b.y - G.y) < 8:
            keys, off = self.face(b.x, b.y)
            return keys if off > 0.1 else g.DOWN | (g.A if self.n % 8 == 0 else 0)
        return self.walk(G.cell(b))

    def hide(self):
        """Walks to the nearest place he can't see, picking up health on the way if it's needed."""
        G = self.game
        field = G.steps_from(G.cell(G), 14)
        kits = [c for c in (self.cell_at(x, y) for x, y, k in G.items if k == "+" and G.life < 70) if c in field]
        if kits:
            return self.walk(min(kits, key=field.get))

        class Spot:
            pass
        for cell in field:
            Spot.x, Spot.y = cell % G.across + .5, cell // G.across + .5
            if not G.grid[cell] and not G.clear_line(Spot, G.boss):
                return self.walk(cell) if cell != G.cell(G) else self.face(G.boss.x, G.boss.y)[0]
        return 0

    def walk(self, goal):
        """Follows the shortest way to a cell, trying every door on it. Walls used as goals are pressed."""
        G = self.game
        here = G.cell(G)
        kept = G.locked
        G.locked = {c for c in kept if c != goal and g.CARDS.get(G.grid[c], ("", ""))[0] not in G.cards}
        field = G.steps_from(goal)
        G.locked = kept
        around = [here + by for by in (1, -1, G.across, -G.across)]
        nxt = min(around, key=lambda c: field.get(c, 999)) if here != goal else goal
        if goal in around:
            nxt = goal
        assert nxt in field, (G.x, G.y, goal)
        keys, off = self.face(nxt % G.across + .5, nxt // G.across + .5)
        if off < 0.3:
            solid = not G.open_cell(nxt)
            keys |= g.UP
            if solid and G.grid[nxt] == g.BLAST and off < .1:
                self.photo("blast door")
                keys = g.DOWN | (g.A if self.n % 10 == 0 else 0)
                if G.shark:
                    self.photo("sharky charges")
            elif solid and self.n % 14 == 0:
                keys |= g.A
        return keys


def finish():
    global SHOTS
    kept = SHOTS
    for level in range(len(g.LEVELS)):
        for secret, reaction, misses in ((True, 0, 0), (False, 14, .3), (False, 24, .45)):
            SHOTS = kept if secret else None
            bot = Bot(secret, reaction, misses, level=level)
            G = bot.game
            print("level %d, bot with %.1f s reaction: %d s, %d health lost, %d times down, %d of %d enemies, %d of %d secrets" % (
                level + 1, reaction / 30, G.time, bot.harm, G.downs, sum(f.state == "down" for f in G.foes), len(G.foes),
                G.secrets, G.total_secrets))
            assert not secret or G.secrets == G.total_secrets
        SHOTS = None
        for skill in (0, 2):
            G = Bot(False, 14, .3, level=level, skill=skill).game
            print("level %d on %s: cleared, %d times down" % (level + 1, g.SKILLS[skill][0], G.downs))
    SHOTS = kept


def locks():
    """Every goal can only be reached once the ones before it are done, whatever the player tries."""
    for number, level in enumerate(g.LEVELS):
        G = g.Game(1, 99)
        G.reset(number)
        at = {k: int(y) * G.across + int(x) for x, y, k in G.items if k in "kq"}
        if G.boss:
            at["boss"] = G.cell(G.boss)
        else:
            at["cage"] = int(G.cage[1]) * G.across + int(G.cage[0])
            at["blast"] = next(c for c in G.locked if G.grid[c] == g.BLAST)
            at["exit"] = G.grid.index(g.EXIT)
            at.update({"jam": G.cell(j) for j in G.jammers if math.hypot(j.x - at["blast"] % G.across, j.y - at["blast"] // G.across) < 9})
        opens = {"k": g.GREEN_DOOR, "q": g.PURPLE_DOOR, "blast": g.BLAST}

        def reach():
            cells = G.steps_from(G.cell(G))
            return {name for name, c in at.items() if any(c + by in cells for by in (0, 1, -1, G.across, -G.across))}
        done = set()
        for goal, *_ in level.goals:
            now = reach()
            assert goal in now, (level.name, goal, "cannot be reached")
            assert goal == "exit" or "exit" not in now or "cage" not in done, (level.name, goal)
            assert goal == "boss" or "boss" not in now, (level.name, goal)
            done.add(goal)
            if goal in opens:
                G.locked = {c for c in G.locked if G.grid[c] != opens[goal]}
        assert not G.locked
        for i, kind in enumerate(G.grid):               # nobody may be shut in forever, except behind the loose walls
            if not kind and i not in G.steps_from(G.cell(G)):
                assert G.total_secrets
    G = g.Game(1, 99)
    G.reset(1)
    G.go("play")
    G.x, G.y, G.angle = 26.5, 18.5, 0.0
    G.gun = 0
    assert G.update(g.A, g.A)[0] == "nope" and G.mode == "play"     # no leaving without the Turtle
    print("goals can only be reached in the right order, and nobody leaves without the captive")


def carry_on():
    """Levels open one after the other, and what was reached is kept."""
    G = g.Game(1, 1)
    assert G.reached == 1
    G.update(g.RIGHT, g.RIGHT)
    assert G.chosen == 0, "a level that wasn't reached could be chosen"
    G.update(g.A, g.A)
    assert G.mode == "skill" and G.skill == g.NORMAL
    G.update(g.A, g.A)
    G.cage = None
    G.x, G.y, G.angle, G.gun = 27.5, 17.5, 0.0, 0
    G.update(g.A, g.A)
    assert G.mode == "clear" and G.progress == 2 and G.reached == 2
    for _ in range(30):
        G.update(0, 0)
    G.update(g.A, g.A)
    assert G.mode == "play" and G.number == 1 and G.friends == {"sharky"}
    again = g.Game(2, 1)
    assert again.reached == 2 and again.chosen == 1
    assert g.Game(99, 1).reached == len(g.LEVELS) and g.Game(-5, 0).reached == 1
    print("clearing a level opens the next one")


def skills():
    """Every difficulty changes what it says, keeps its own times, and older saved files still load."""
    hits = []
    for skill in range(3):
        G = g.Game(1, 99)
        assert G.skill == g.NORMAL
        G.update(g.A, g.A)
        for key in {0: [g.UP, g.UP], 1: [], 2: [g.DOWN, g.DOWN]}[skill]:
            G.update(key, key)
        assert G.skill == skill
        G.update(g.A, g.A)
        G.start_level(3)
        G.shell = 0
        G.harm(20)
        guard = next(f for f in G.foes if type(f) is g.Guard)
        hits.append((100 - G.life, next(f for f in G.foes if type(f) is g.Robot).life, guard.life, G.boss.life))
        G.time = 50
        G.finish()
        assert G.times == [0, 0, 0, 50] and sum(map(sum, G.best)) == 50
        again = g.Game(G.keep()[0], 1, G.keep()[1:])
        assert again.keep() == G.keep() and again.skill == skill and again.times == G.times
    assert hits == [(12, 3, 8, 9), (20, 3, 8, 9), (25, 3, 9, 10)], hits
    for old in ((), (95, 0, 0, 0)):
        G = g.Game(2, 1, old)
        assert G.skill == g.NORMAL and G.times == list(old or (0, 0, 0, 0)) and len(G.keep()) == 14
    g.Game(1, 1, (1, 2, 3, 4, 99, 5))                   # a damaged file must not stop the game
    G = g.Game(1, 99)
    G.update(g.A, g.A)
    G.update(g.B, g.B)
    G.update(0, 0)
    assert G.mode == "title" and not G.quit, "B in the menu must go back, not exit"
    print("easy, normal and hard work, with their own best times")


def shell():
    """The Turtle's shell takes exactly its number of hits, and comes back after a defeat."""
    G = g.Game(1, 99)
    G.start_level(1)
    G.friends.add("turtle")
    G.place()
    for _ in range(g.SHELL):
        assert G.harm(50) == ["shell"] and G.life == 100
    assert G.harm(150) == ["ouch"] and G.life == 0
    G.place()
    assert G.shell == g.SHELL
    print("the shell blocks %d hits" % g.SHELL)


def jammers():
    """A jammer stops Sharky and the refill until it is shot, or switched off by hand with an empty zapper."""
    G = g.Game(1, 99)
    G.start_level(2)
    j = next(j for j in G.jammers if j.y < 6)
    G.foes = []
    G.x, G.y, G.angle, G.charge, G.gun = j.x - 1, j.y, 0.0, 0.0, 0.0
    for _ in range(90):
        G.update(0, 0)
    assert G.jammed and G.charge == 0
    G.update(g.DOWN, 0)
    assert "static" in G.update(g.DOWN | g.A, g.A) and not G.shark
    G.x, G.y, G.gun = j.x - 1, j.y, 0.0
    G.update(0, 0)
    G.update(g.A, g.A)
    assert j.state == "down" and not G.jammed
    for _ in range(90):
        G.update(0, 0)
    assert G.charge > 2
    G.update(g.DOWN, 0)
    assert "shark" in G.update(g.DOWN | g.A, g.A) and G.shark
    print("jammers block Sharky and the refill until they are down")


def squirrel():
    """NUTZ brings one health case when you're hurt, then rests, and marks secrets nearby."""
    G = g.Game(1, 99)
    G.start_level(2)
    G.foes, G.friends = [], {"nutz"}
    G.x, G.y = 26.5, 18.5
    before = len(G.items)
    G.life = 100
    G.update(0, 0)
    assert len(G.items) == before and G.grid.index(g.LOOSE_WALLS[2], 400) in G.marked
    G.life = 40
    assert "nutz" in G.update(0, 0) and len(G.items) == before + 1
    for _ in range(300):
        G.update(0, 0)
    assert len(G.items) == before + 1
    G.x, G.y = G.items[-1][:2]
    G.update(0, 0)
    assert G.life == 65
    print("NUTZ brings a health case and marks secrets")


def twin():
    """The fight: the shield, the copies, the antenna, trying again, and the ending."""
    G = g.Game(1, 99, (100, 200, 300))
    G.start_level(3)
    b = G.boss
    G.foes = [b]
    G.life, G.charge = 100, 99.0

    def stand():                                        # in front of him, with nobody in between
        G.x, G.y, G.angle = b.x - 2, b.y, 0.0
        G.foes = [f for f in G.foes if f is b or isinstance(f, g.Copy)]
        G.life, G.gun, b.cool, b.big_in = 100, 0.0, 9, 99

    def shoot():
        b.x, b.y = 22.5, 7.5
        stand()
        G.update(0, 0)
        return G.update(g.A, g.A)

    def shark():
        b.x, b.y = 22.5, 7.5
        stand()
        G.shark_rest = 0.0
        G.update(g.DOWN, 0)
        heard = G.update(g.DOWN | g.A, g.A)
        for _ in range(20):
            heard += G.update(0, 0)
        return heard
    b.x, b.y = 22.5, 7.5
    stand()
    for _ in range(20):
        G.update(0, 0)
    assert b.state != "wait" and b.part == 1 and b.shield
    assert "shield" in shoot() and b.life == b.__class__.life, "the zapper went through his shield"
    assert "crack" in shark() and not b.shield
    for _ in range(int(g.SHIELD_OFF * 30) + 5):
        stand()
        G.update(0, 0)
    assert b.shield, "his shield never came back"
    shark()
    while b.part == 1:
        shoot()
    fakes = [f for f in G.foes if isinstance(f, g.Copy)]
    assert len(fakes) == 2 and not b.shield and not b.marked and G.shell == g.SHELL
    for _ in range(80):
        G.life = 100
        G.update(0, 0)
    assert b.marked
    G.life, G.shell = 0, 0                              # beaten: the same part starts again
    G.update(0, 0)
    assert G.mode == "over"
    for _ in range(30):
        G.update(0, 0)
    G.update(g.A, g.A)
    assert G.mode == "play" and b.part == 2 and b.state == "wait" and b.life == b.__class__.life
    assert not any(isinstance(f, g.Copy) for f in G.foes)
    b.x, b.y = 22.5, 7.5
    stand()
    for _ in range(20):
        G.update(0, 0)
    while b.part == 2:
        G.foes = [b]
        shoot()
    assert b.shield and G.jammed and G.antenna.state != "down"
    assert "static" in shark()
    G.stop_jammer(G.antenna)
    assert not G.jammed and "crack" in shark()
    while not G.won:
        shoot()
    for _ in range(120):
        if G.mode == "play":
            G.update(0, 0)
    assert G.mode == "clear" and all(G.times) and G.times[:3] == [100, 200, 300]
    # the big shot: a pillar or the shell stops it, nothing else does
    for where, shell, lost in (((21.5, 3.5), 0, 35), ((21.5, 3.5), 2, 0), ((25.5, 5.5), 0, 0)):
        G.start_level(3)
        b = G.boss
        G.foes = [b]
        b.x, b.y = 21.5, 5.5
        G.x, G.y, G.shell = where[0], where[1], shell
        b.state, b.clock, b.sees, b.drone_in = "charge", 0.01, False, 99
        G.update(0, 0)
        assert 100 - G.life == lost, (where, shell, G.life)
    print("the fight works part by part, can be tried again, and ends the game")


def room():
    """Evil Twin can only be fought inside his room, and the door works again after a defeat."""
    G = g.Game(1, 99)
    G.start_level(3)
    b, door = G.boss, G.entry
    G.foes, G.charge = [b], 99.0
    y = door // G.across + 0.5
    G.cards.add("k")
    G.x, G.y, G.angle = 12.5, y, 0.0
    G.spawn = (12.5, y, 0.0)
    assert "door" in G.update(g.A, g.A)
    for _ in range(30):
        G.update(0, 0)
    b.x, b.y = 18.5, y                                  # in plain sight of the open door
    for _ in range(20):
        G.update(0, 0)
    G.opening[door] = 99
    assert b.state == "wait", "he woke with the player in the corridor"
    G.update(g.A, g.A)
    assert b.state == "wait" and b.life == b.full and b.shield and "ROOM" in G.note
    for _ in range(60):                                 # walk in
        G.update(g.UP, 0)
        if b.state != "wait":
            break
    assert b.state != "wait" and G.inside() and G.shut and G.doors[door] == 0
    G.x, G.angle = 14.4, math.pi
    assert "nope" in G.update(g.A, g.A) and "SHUT" in G.note and not G.open_cell(door)
    for part in (1, 3):                                 # beaten: the door can be opened again, and the message fits
        b.part = part
        if part == 3:
            G.x, G.y, G.angle = 12.5, y, 0.0
            assert "door" in G.update(g.A, g.A)
            for _ in range(30):
                G.update(0, 0)
            G.x = 15.5
            G.jammers = [G.antenna]
            b.x, b.y = 18.5, y
            for _ in range(20):
                G.update(0, 0)
            assert G.shut and "ANTENNA" in G.note, G.note
        G.life, G.shell = 0, 0
        G.update(0, 0)
        assert G.mode == "over"
        for _ in range(30):
            G.update(0, 0)
        G.update(g.A, g.A)
        assert G.mode == "play" and not G.shut and door not in G.locked
    b.part = 2                                          # no shield: a shot from the far side of the room starts the fight
    b.rest()
    G.x, G.y, G.angle, G.gun = 14.5, 14.5, 0.0, 0.0
    b.x, b.y = 26.0, 14.5
    G.update(g.A, g.A)
    assert b.state != "wait" and b.life == b.full and G.shut
    print("Evil Twin only fights inside his room, and the door opens again after a defeat")


def buttons():
    """Taps shorter than a picture count, doors open right after a shot, and B on the title is forgotten."""
    G = g.Game(1, 99)
    G.start_level(0)
    G.foes, G.gun, angle = [], 0.0, G.angle
    assert "zap" in G.update(0, g.A) and G.gun > 0      # pressed and let go between two pictures
    G.update(0, g.RIGHT)
    assert G.angle != angle
    cell = next(c for c in G.doors if G.grid[c] == g.DOOR)
    G.x, G.y, G.angle, G.gun = cell % G.across - 0.4, cell // G.across + 0.5, 0.0, 0.4
    assert "door" in G.update(g.A, g.A)
    G.go("title")
    G.update(g.B, g.B)
    G.update(g.B | g.A, g.A)
    G.update(0, 0)
    G.go("title")
    G.update(0, 0)
    assert not G.quit
    G.start_level(1)                                    # a guard wakes up when shot from far away
    guard = next(f for f in G.foes if type(f) is g.Guard)
    G.foes = [guard]
    for i in range(G.across + 1, len(G.grid) - G.across):
        if i % G.across not in (0, G.across - 1):
            G.grid[i] = 0
    guard.x, guard.y, G.x, G.y, G.angle, G.gun = 14.5, 10.5, 3.5, 10.5, 0.0, 0.0
    G.update(g.A, g.A)
    assert guard.state != "wait" and guard.life == guard.full - 1
    print("short taps count, doors open right after a shot, and far shots wake enemies")


def lose():
    """A player who does nothing in front of the enemies loses, and can then carry on."""
    p = Player()
    G = p.game
    G.start_level(0)
    G.x, G.y = 12.5, 2.5
    for _ in range(30 * 120):
        p.step(0)
        if G.mode == "over":
            break
    assert G.mode == "over"
    print("doing nothing in the guard room loses after %.0f s" % G.time)
    for _ in range(30):
        p.step(0)
    p.tap(g.A)
    assert G.mode == "play" and G.life == 100 and G.downs == 1


def mash(seconds):
    """Random buttons: nothing may crash, and nobody may end up inside a wall."""
    rnd = random.Random(7)
    p = Player()
    G = p.game
    keys, seen = 0, {}
    for n in range(seconds * 30):
        if n % 8 == 0:
            keys = rnd.choice((0, 1, 1, 1, 5, 9, 2, 4, 8, 16, 17, 18, 32 if rnd.random() < .1 else 1))
        p.step(keys, n % 3 == 0)
        G.quit = G.leaving = False
        if n % 9000 == 4500:                            # also wander about with everything unlocked
            G.reset(rnd.randrange(len(g.LEVELS)))
            G.cards, G.friends, G.cage, G.shell = {"k", "q"}, {"sharky", "turtle", "nutz"}, None, g.SHELL
            G.x, G.y = rnd.choice([(x + .5, y + .5) for y in range(1, len(G.grid) // G.across - 1) for x in range(1, 29) if not G.grid[y * G.across + x]])
        seen[G.mode] = seen.get(G.mode, 0) + 1
        if G.mode == "play":
            for who in [G] + G.foes + ([G.shark] if G.shark else []):
                kind = G.grid[G.cell(who)]
                assert kind == 0 or kind >= g.DOOR, (who.x, who.y)
    print("random buttons for %d game seconds, steps in each mode: %s" % (seconds, seen))


def every_view():
    """Draws from many places and directions, with enemies close, far and behind, at every detail level."""
    G = g.Game()
    n = 0
    for number, wide in [(n, wide) for n in range(len(g.LEVELS)) for wide in g.DETAILS]:
        G.reset(number)
        G.wide = wide
        G.mode = "play"
        for cell, kind in enumerate(G.grid):
            if kind:
                continue
            for k in range(6):
                G.x, G.y = cell % G.across + (.25, .5, .75)[k % 3], cell // G.across + (.25, .75)[k % 2]
                G.angle = k * math.tau / 6 + cell
                G.doors = {d: k / 5 for d in G.doors}
                for i, foe in enumerate(G.foes[-6:]):
                    foe.x, foe.y = G.x + .31 + (k + i) % 4 * .4, G.y + i * .2
                assert len(G.draw()[0][1]) == g.W * g.H * 2
                n += 1
    print("%d views drawn at the right size" % n)


def speed():
    p = Player()
    p.tap(g.DOWN)
    G = p.game
    n = 0
    while G.mode == "bench":
        t0 = time.perf_counter()
        p.step(0)
        mode, t = G.mode, time.perf_counter()
        p.picture()
        G.measured(mode, t - t0, time.perf_counter() - t, 0)
        n += 1
        if n in (150, 400):
            p.shot("bench%d" % n)
    assert G.mode == "results"
    p.shot("results")
    print("\n".join(G.report()))


locks()
carry_on()
skills()
shell()
jammers()
squirrel()
twin()
room()
buttons()
finish()
lose()
every_view()
speed()
mash(1200)
print("all checks passed")
