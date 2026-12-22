"""Select the daily display and update only the managed README block."""
import os
import re
import shutil
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

GAMES = {
    'pacman': ('Pac-Man', 'pacman.svg', 'Pac-Man contribution animation'),
    'shooter': ('Space Shooter', 'space-shooter.gif', 'Space Shooter contribution animation'),
    'city': ('3D Contribution Graph', 'contribution-3d.svg', 'Purple and gold 3D contribution graph'),
}
ANCHOR = date(2026, 12, 22)
TZ = ZoneInfo('Asia/Kuala_Lumpur')
START, END = '<!-- ARCADE:START -->', '<!-- ARCADE:END -->'


def game_for(day, mode='auto'):
    if mode == 'auto':
        return tuple(GAMES)[(day - ANCHOR).days % len(GAMES)]
    if mode not in GAMES:
        raise ValueError(f'Unknown mode: {mode}')
    return mode


def update_readme(text, game, day):
    name, filename, alt = GAMES[game]
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError('README must contain exactly one ARCADE:START and ARCADE:END marker.')
    pattern = re.escape(START) + r'.*?' + re.escape(END)
    block = (f'{START}\n**NOW SHOWING // {name}** · {day} MYT\n\n'
             f'<img src="./assets/{filename}" alt="{alt}" width="100%" />\n{END}')
    updated, n = re.subn(pattern, lambda _: block, text, flags=re.S)
    if n != 1:
        raise ValueError('Arcade markers must be in the correct order.')
    return updated


def package(game, day, root=Path('.')):
    date.fromisoformat(day)
    _, filename, _ = GAMES[game]
    source = root / 'assets' / filename
    telemetry = root / 'assets' / 'telemetry.svg'
    for f in (source, telemetry):
        if not f.is_file() or f.stat().st_size == 0:
            raise RuntimeError(f'Expected output missing: {f}')
    out = root / 'publish'
    if out.exists():
        shutil.rmtree(out)
    (out / 'assets').mkdir(parents=True)
    for f in (source, telemetry):
        shutil.copyfile(f, out / 'assets' / f.name)
    text = (root / 'README.md').read_text(encoding='utf-8')
    (out / 'README.md').write_text(update_readme(text, game, day), encoding='utf-8')


if __name__ == '__main__':
    if sys.argv[1:] == ['select']:
        today = datetime.now(TZ).date()
        game = game_for(today, os.environ.get('ROTATION_MODE', 'auto'))
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as out:
            out.write(f'game={game}\ndate={today.isoformat()}\n')
        print(f'{today}: {game}')
    elif sys.argv[1:] == ['package']:
        package(os.environ['SELECTED_GAME'], os.environ['LOCAL_DATE'])
    else:
        raise SystemExit('Usage: profile.py select|package')
