#!/usr/bin/env python3
"""Before you update OpenCore: shows which settings are new, gone or changed, and can add the new ones to a copy."""
import argparse
import plistlib
import sys
from pathlib import Path
import update as U

TITLES = {'new': 'New settings. Your config does not have them yet:', 'gone': 'No longer used. OpenCore will complain about them:', 'type': 'Another type of value is expected. Change these by hand:'}


def lines(what, part, mine):
    """One line per setting. The same setting in many list entries becomes one line."""
    groups = {}
    for _, path, old, new in part:
        groups.setdefault(tuple('*' if isinstance(p, int) else p for p in path), []).append((path, old, new))
    for key, rows in groups.items():
        for path, old, new in rows[:1] if len(rows) > 3 else rows:
            name = f'{" > ".join(key[:key.index("*")])} > each of {len(rows)} entries > {" > ".join(key[key.index("*") + 1:])}' if len(rows) > 3 else U.name(path, mine)
            if what == 'new':
                yield f'{name} = {U.show(new)}'
            elif what == 'gone':
                yield f'{name} (yours: {U.show(old)})' if len(rows) <= 3 else name
            else:
                yield f'{name}: {U.kind(old)} now, {U.kind(new)} needed'


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('config', help='your config.plist')
    a.add_argument('sample', help='Docs/Sample.plist from the OpenCore version you are moving to')
    a.add_argument('-o', '--output', help='write an updated copy to this new file')
    a.add_argument('--remove-old', action='store_true', help='also leave out settings that the new version no longer has')
    o = a.parse_args(argv)
    try:
        mine, sample = U.load(o.config), U.load(o.sample)
    except U.Problem as e:
        sys.exit(f'Error: {e}')
    rows = list(U.compare(mine, sample))
    for what, title in TITLES.items():
        part = [r for r in rows if r[0] == what]
        if not part:
            continue
        print(title)
        for line in lines(what, part, mine):
            print('  ' + line)
        print()
    if not rows:
        print('Nothing to change. Your config has the same settings as the sample.')
    if o.output:
        out = Path(o.output)
        if out.exists():
            sys.exit(f'Error: {out} already exists. Choose a new name.')
        out.write_bytes(plistlib.dumps(U.merge(mine, sample, o.remove_old), sort_keys=False))
        left = [r for r in U.compare(U.load(out), sample)]
        print(f'Written: {out}. ' + (f'{len(left)} points are left for you to decide.' if left else 'It matches the sample.') + ' Check it with ocvalidate before you use it.')
    return 1 if rows else 0


if __name__ == '__main__':
    sys.exit(main())
