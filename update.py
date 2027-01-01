"""Compares an OpenCore config with the Sample.plist of another OpenCore version."""
import copy
import plistlib

# free-form maps: their keys belong to the user, so they are never compared
FREE = {('DeviceProperties', 'Add'), ('DeviceProperties', 'Delete'), ('NVRAM', 'Add'), ('NVRAM', 'Delete'), ('NVRAM', 'LegacySchema')}


class Problem(ValueError):
    pass


def load(path):
    try:
        with open(path, 'rb') as f:
            d = plistlib.load(f)
    except OSError as e:
        raise Problem(f'cannot read {path}: {e.strerror}')
    except Exception as e:
        raise Problem(f'{path} is not a readable plist file: {e}')
    if not isinstance(d, dict) or not {'Booter', 'Kernel', 'Misc', 'UEFI'} <= set(d):
        raise Problem(f'{path} is not an OpenCore configuration')
    return d


def kind(v):
    return {bool: 'Boolean', int: 'Number', float: 'Number', str: 'String', bytes: 'Data', dict: 'Dictionary', list: 'Array'}.get(type(v), type(v).__name__)


def show(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, bytes):
        return v.hex().upper() or 'empty'
    if isinstance(v, (dict, list)):
        return f'{kind(v)} with {len(v)} entries' if v else f'empty {kind(v)}'
    return repr(v) if isinstance(v, str) else str(v)


def pattern(rows):
    """One entry that holds every key used in a list of the sample."""
    out = {}
    for r in rows:
        for k, v in r.items():
            out.setdefault(k, v)
    return out


def blank(v):
    """A harmless value of the same type, for a key that is new inside a list entry."""
    return {'Boolean': False, 'Number': 0, 'String': '', 'Data': b'', 'Dictionary': {}, 'Array': []}[kind(v)]


def compare(mine, sample, path=()):
    """Yields (what, path, mine, sample); what is new, gone or type."""
    for k in sample:
        if str(k).startswith('#'):
            continue
        here = path + (k,)
        if k not in mine:
            yield 'new', here, None, sample[k]
        elif kind(mine[k]) != kind(sample[k]):
            yield 'type', here, mine[k], sample[k]
        elif here in FREE:
            continue
        elif isinstance(sample[k], dict):
            yield from compare(mine[k], sample[k], here)
        elif isinstance(sample[k], list):
            rows = [r for r in sample[k] if isinstance(r, dict)]
            if not rows:
                continue
            want = pattern(rows)
            for i, r in enumerate(mine[k]):
                if isinstance(r, dict):
                    yield from ((w, p, m, blank(s) if w == 'new' else s) for w, p, m, s in compare(r, want, here + (i,)))
                else:
                    yield 'type', here + (i,), r, want
    for k in mine:
        if k not in sample and not str(k).startswith('#'):
            yield 'gone', path + (k,), mine[k], None


def merge(mine, sample, remove=False):
    """A copy of the config with the new keys added. Old keys stay unless remove is set. Types are never changed."""
    out = copy.deepcopy(mine)
    for what, path, _, value in list(compare(mine, sample)):
        at = out
        for p in path[:-1]:
            at = at[p]
        if what == 'new':
            at[path[-1]] = copy.deepcopy(value)
        elif what == 'gone' and remove:
            del at[path[-1]]
    return out


def name(path, config):
    """Readable path; list entries show the file they are about."""
    out, at = [], config
    for p in path:
        at = at[p] if isinstance(at, (dict, list)) and (isinstance(at, list) or p in at) else {}
        label = next((str(at[k]) for k in ('BundlePath', 'Path', 'Comment') if isinstance(at, dict) and at.get(k)), '') if isinstance(p, int) else ''
        out.append(f'{p} ({label.split("/")[-1]})' if label else str(p))
    return ' > '.join(out)
