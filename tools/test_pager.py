"""Runs the real play_pager.py with ordinary files standing in for the Pager's screen, buttons, buzzer and motor.

Run: python tools/test_pager.py [slow]   (slow = pretend each picture takes the Pager's ~100 ms)
"""
import gc
import os
import runpy
import struct
import sys
import tempfile
import threading
import time

GAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "library", "user", "games", "PwnTheBunker", "game")
SLOW = "slow" in sys.argv
UP, DOWN, LEFT, RIGHT, A, B = 103, 108, 105, 106, 305, 304
work = tempfile.mkdtemp(prefix="pwnthebunker_")


def path(name, data=b""):
    full = os.path.join(work, name)
    with open(full, "wb") as f:
        f.write(data)
    return full


if not hasattr(os, "pwrite"):                           # Windows
    def pwrite(fd, data, at):
        os.lseek(fd, at, 0)
        return os.write(fd, data)
    os.pwrite, os.O_NONBLOCK = pwrite, 0
if os.name == "nt":                                     # screen and button files must not be read as text
    real_open = os.open
    os.open = lambda p, flags, *more: real_open(p, flags | os.O_BINARY, *more)
if SLOW:
    fast = os.pwrite

    def slow(fd, data, at):
        time.sleep(0.1)
        return fast(fd, data, at)
    os.pwrite = slow

fb, keys = path("fb", bytes(480 * 444)), path("keys")
os.mkdir(os.path.join(work, "buzzer"))
for name, data in (("buzzer/frequency", b"1000\n"), ("buzzer/brightness", b"0\n"), ("motor", b"0\n")):
    path(name, data)
report, progress = os.path.join(work, "speed.txt"), os.path.join(work, "progress.txt")
os.environ.update(PTB_FB=fb, PTB_INPUT=keys, PTB_BUZZER=os.path.join(work, "buzzer"),
                  PTB_VIBRATOR=os.path.join(work, "motor"), PTB_REPORT=report, PTB_SAVE=progress, PTB_OPEN="1")
pictures = []


def press(code, seconds):
    with open(keys, "ab", buffering=0) as f:
        f.write(struct.pack("llHHi", 0, 0, 1, code, 1) + struct.pack("llHHi", 0, 0, 0, 0, 0))
        time.sleep(seconds)
        f.write(struct.pack("llHHi", 0, 0, 1, code, 0))
    time.sleep(0.35)


def look(name):
    with open(fb, "rb") as f:
        pictures.append((name, f.read()))


def fingers():
    time.sleep(2.5)
    look("title")
    press(A, 0.1)
    press(DOWN, 0.1)                                    # hard
    look("difficulty")
    press(A, 0.1)
    press(B, 0.1)
    press(RIGHT, 0.1)                                   # 100 rays
    press(A, 0.1)
    press(UP, 0.8)
    press(A, 0.1)                                       # door
    time.sleep(0.8)
    press(UP, 1.2)
    press(LEFT, 0.5)
    look("play")
    for thing in gc.get_objects():                      # as if the level had just been cleared
        if type(thing).__name__ == "Game":
            thing.progress, thing.times[0] = 2, 95
    press(B, 0.1)
    look("pause")
    press(DOWN, 0.1)
    press(DOWN, 0.1)                                    # speed test
    time.sleep(17.5)
    look("results")
    press(A, 0.1)
    press(A, 0.1)
    press(B, 2.4)                                       # long press leaves from anywhere


with open(progress, "w") as f:                          # what versions before 0.5.0 saved
    f.write("1\n")
threading.Thread(target=fingers, daemon=True).start()
sys.path.insert(0, GAME)
sys.dont_write_bytecode = True
start = time.monotonic()
runpy.run_path(os.path.join(GAME, "play_pager.py"), run_name="__main__")
print("game ended by itself after %.0f s" % (time.monotonic() - start))
for name, data in pictures:
    assert len(data) == 480 * 444 and len(set(data)) > 4, name
assert len({data for _, data in pictures}) == 5, "two screens look the same"
with open(fb, "rb") as f:
    assert not any(f.read()), "screen not cleared"
for name, wanted in (("motor", b"0"), ("buzzer/brightness", b"0"), ("buzzer/frequency", b"1000")):
    with open(os.path.join(work, name), "rb") as f:
        assert f.read().split()[0] == wanted, name
with open(report) as f:
    text = f.read()
assert text.count("speed test,") == 4 and "playing, 100 rays" in text, text
with open(progress) as f:
    assert f.read() == "2 0 0 0 0 2 0 0 0 0 95 0 0 0\n", "progress not saved"
print("screens, buttons, buzzer, motor, saved progress and report are all fine")
