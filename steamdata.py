"""Read Steam configuration and shortcuts. Steam owns all configuration writes."""
from pathlib import Path
import re
import struct
import zlib


def text_vdf(text, strict=False):
    tokens = re.finditer(r'"((?:[^"\\]|\\.)*)"|([{}])|//[^\n]*', text)
    root = {}; stack = [root]; key = None
    end = 0
    for token in tokens:
        if strict and '"' in text[end:token.start()]:
            raise ValueError('Invalid Steam string')
        end = token.end()
        value, brace = token.groups()
        if value is None and brace is None:
            continue  # A // comment does not alter the current key or nesting.
        if value is not None:
            value = value.replace('\\"', '"').replace('\\\\', '\\')
            if key is None:
                key = value.lower()
            else:
                stack[-1][key] = value; key = None
        elif brace == '{':
            child = {}; stack[-1][key or ''] = child; stack.append(child); key = None
        elif strict and (len(stack) == 1 or key is not None):
            raise ValueError('Invalid Steam configuration')
        elif brace == '}' and len(stack) > 1:
            stack.pop(); key = None
    if strict and (len(stack) != 1 or key is not None or '"' in text[end:]):
        raise ValueError('Incomplete Steam configuration')
    return root


def binary_vdf(data):
    pos = 0
    def string():
        nonlocal pos
        end = data.index(0, pos)
        value = data[pos:end].decode('utf8', errors='replace'); pos = end + 1
        return value
    def object_value(depth=0):
        nonlocal pos
        if depth > 32:
            raise ValueError('Shortcut nesting limit')
        result = {}
        while pos < len(data):
            kind = data[pos]; pos += 1
            if kind == 8:
                return result
            key = string().lower()
            if kind == 0:
                value = object_value(depth+1)
            elif kind == 1:
                value = string()
            elif kind in (2, 3, 4, 6):
                value = struct.unpack_from('<I', data, pos)[0]; pos += 4
            elif kind == 7:
                value = struct.unpack_from('<Q', data, pos)[0]; pos += 8
            else:
                raise ValueError('Unsupported shortcut field')
            result[key] = value
        if depth==0:
            return result
        raise ValueError('Truncated shortcuts')
    return object_value()


def steam_root(home):
    for rel in ('.local/share/Steam', '.steam/steam', '.steam/root'):
        root = Path(home)/rel
        if (root/'steamapps').is_dir():
            return root.resolve()
    return Path(home)/'.local/share/Steam'


def config_files(home, name):
    times = {}
    for path in (steam_root(home)/'userdata').glob('*/config/'+name):
        try:
            times[path] = path.stat().st_mtime
        except OSError:
            continue
    return sorted(times, key=times.get, reverse=True)


def valid_id(value):
    return bool(re.fullmatch(r'[1-9][0-9]{0,9}', str(value))) and int(value) <= 0xffffffff


def shortcuts(home, account_id=None):
    if account_id is not None and not valid_id(account_id):
        return []
    found = {}
    files = config_files(home, 'shortcuts.vdf') if account_id is None else [
        steam_root(home)/'userdata'/str(account_id)/'config/shortcuts.vdf']
    for file in files:
        try:
            values = binary_vdf(file.read_bytes()).get('shortcuts', {})
            if not isinstance(values, dict):
                continue
            for item in values.values():
                if not isinstance(item, dict) or not all(isinstance(item.get(key, ''), str)
                        for key in ('appname', 'exe', 'startdir', 'launchoptions')):
                    continue
                name = item.get('appname', ''); exe = item.get('exe', '').strip()
                start = item.get('startdir', '').strip('" ')
                appid = str(item.get('appid') or (zlib.crc32((exe+name).encode()) | 0x80000000))
                if not name or not valid_id(appid):
                    continue
                match = re.match(r'"([^"\n]+)"|([^\s]+)', exe)
                executable = (match.group(1) or match.group(2)) if match else ''
                try:
                    # Some shortcut managers save an unquoted executable path with spaces.
                    if exe.lower().endswith('.exe') and exe != executable and Path(exe).is_absolute() and Path(exe).is_file():
                        executable = exe
                    root = Path(executable).parent if executable.lower().endswith('.exe') else Path(start)
                    if not root.is_absolute() or not root.is_dir():
                        continue
                    root = root.resolve()
                except (OSError, RuntimeError, ValueError):
                    continue
                if appid not in found:
                    found[appid] = dict(appid=appid, name=name, path=str(root), build='',
                                        source='shortcut', shortcut_launch=item.get('launchoptions',''))
        except (OSError, ValueError, KeyError, struct.error):
            continue
    return list(found.values())


def launch_options(home, appid, account_id=None):
    """Never infer the active user from a file timestamp or another account."""
    if not valid_id(account_id) or not valid_id(appid):
        return None
    if int(appid) >= 0x80000000:
        for game in shortcuts(home, account_id):
            if game['appid'] == str(appid):
                return game['shortcut_launch']
        return None
    file = steam_root(home)/'userdata'/str(account_id)/'config/localconfig.vdf'
    try:
        node = text_vdf(file.read_text(encoding='utf8'), strict=True)
        for key in ('userlocalconfigstore','software','valve','steam','apps',str(appid)):
            node = node[key]
        value = node.get('launchoptions', None)
        return value if isinstance(value, str) else None
    except (OSError, AttributeError, ValueError, KeyError, TypeError):
        return None
