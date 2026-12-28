# Pwn the Bunker – a first-person 3D game for the [WiFi Pineapple Pager](https://hak5.org/products/wifi-pineapple-pager)

<p align="center"><img src="docs/logo.png" width="300" alt="Pwn the Bunker logo"></p>

[![Buy Me a Coffee](https://img.shields.io/badge/Buy_me_a_coffee-support-FFDD00?logo=buymeacoffee&logoColor=black)](https://www.buymeacoffee.com/sect0101)

<p align="center"><img src="docs/hero.gif" width="720" alt="Pwn the Bunker in motion: the title, robots in the guard room, a guard in the server halls, Sharky in the tunnels, and the fight with Evil Twin"></p>

Evil Twin has locked up the team in his bunker. Play **Tac-Pine**, break out **Sharky**, the **Turtle** and **NUTZ**, and take the bunker back. Everyone you free helps you from then on. An original game with its own levels, art and sounds. It never touches a radio.

> **Version 1.0.0.** Four levels, a boss fight, three difficulties and an ending. All four levels were played on a real Pager before release.

**Written in DuckyScript™ + Bash (and Python standard library) for the WiFi Pineapple Pager. A community payload, not supported or guaranteed by Hak5.** The layout follows the official [hak5/wifipineapplepager-payloads](https://github.com/hak5/wifipineapplepager-payloads) library, so the payload folder can be copied straight to the Pager.

## Payloads

| Payload | Category | Description |
|---|---|---|
| [PwnTheBunker](library/user/games/PwnTheBunker) | user / games | First-person 3D game: keycards, secret rooms, robots, drones, guards, jammer antennas and a boss fight |

## In action

| | |
|:---:|:---:|
| ![Two robots and a drone attack in the guard room and are shot down one by one](docs/robots.gif)<br>Level 1: the guard room | ![A red guard walks up between the server racks, fires, and goes down, then a drone attacks](docs/guard.gif)<br>Level 2: guards take more hits |
| ![The jammer is down, so Sharky answers the call and charges ahead, then two robots attack](docs/sharky.gif)<br>Level 3: jammer down, Sharky is back | ![Evil Twin fires from behind his blue shield, NUTZ brings a health case and Sharky breaks the shield](docs/evil-twin.gif)<br>Level 4: Evil Twin and his shield |

Recorded on a PC straight from the game with the sharpest detail setting (200 rays), at the game's own speed and ten pictures a second. The test player from `tools` has the buttons.

## Screenshots

Straight from the game, at twice the Pager's 480x222 screen size and with the sharpest detail setting (200 rays). The game starts at 80 rays, which is faster.

<p align="center"><img src="docs/title.png" width="98%" alt="Pwn the Bunker title screen with Tac-Pine"></p>
<p align="center"><img src="docs/cell-block.png" width="49%" alt="Level 1, The Cell Block: a robot takes aim in the guard room"> <img src="docs/server-halls.png" width="49%" alt="Level 2, The Server Halls: a guard beside the server racks"></p>
<p align="center"><img src="docs/antenna-tunnels.png" width="49%" alt="Level 3, The Antenna Tunnels: a jammer antenna with a robot beside it"> <img src="docs/nutz.png" width="49%" alt="NUTZ in his cage"></p>
<p align="center"><img src="docs/shield.png" width="49%" alt="Level 4, The Command Room: Evil Twin behind his blue shield"> <img src="docs/copies.png" width="49%" alt="Evil Twin and two copies, with the real one marked in yellow"></p>
<p align="center"><img src="docs/difficulty.png" width="49%" alt="The difficulty menu: Easy, Normal and Hard"> <img src="docs/ending.png" width="49%" alt="The ending with the whole crew and the best times"></p>

## Quick start

1. Copy the `PwnTheBunker` folder to `/root/payloads/user/games/` on the Pager.
2. Run **Pwn the Bunker** from the payload menu.

Controls, tips and how to beat each level: [library/user/games/PwnTheBunker/README.md](library/user/games/PwnTheBunker/README.md).

## Play on a PC

On Windows with Python 3, run `python play_pc.py` (or double-click `play_pc.bat`). Arrow keys or WASD move and turn, Space fires, X pauses, + and - resize.

## Repository layout

```
library/
└── user/
    └── games/
        └── PwnTheBunker/
            ├── payload.sh          # the payload: checks, screen takeover, launch
            ├── README.md           # full usage
            └── game/
                ├── play_pager.py   # Pager screen, buttons, buzzer and vibration
                ├── game.py         # rules, enemies, the boss fight and the menus
                ├── engine.py       # the 3D view
                ├── level.py        # the maps, as editable text
                ├── art.py          # wall textures and pixel art, as editable text
                ├── sounds.py       # sound effects and jingles
                └── gfx.py, font.py # drawing in the Pager's screen format
play_pc.py, play_pc.bat     # Windows version
tools/
├── make_pager_zip.py       # builds the ready-to-copy zip
├── test_game.py            # bots that prove every level can be finished
├── test_pager.py           # runs the Pager version with stand-in hardware
└── test_launcher.sh        # runs payload.sh with stand-in Pager commands
```

## Legal

WiFi Pineapple and DuckyScript are trademarks of Hak5 LLC. This project is not affiliated with or endorsed by Hak5. The 5x7 bitmap font is from pagerctl by brAinphreAk ([MIT License](library/user/games/PwnTheBunker/THIRD-PARTY-LICENSES.txt)).

## License

[GPL-3.0](LICENSE)
