"""Read Steam configuration and shortcuts. Steam owns all configuration writes."""
from pathlib import Path
import re
import struct
import zlib


def text_vdf(text, strict=False):
    tokens = re.finditer(r'"((?:[^"\\]|\\.)*)"|([{}])|//[^\n]*', text)
    root = {}; stack = [root]; key = None
    for token in tokens:
        value, brace = token.groups()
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
    if strict and (len(stack) != 1 or key is not None):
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
    return sorted((steam_root(home)/'userdata').glob('*/config/'+name),
                  key=lambda p: p.stat().st_mtime, reverse=True)


def shortcuts(home, account_id=None):
    found = {}
    files = config_files(home, 'shortcuts.vdf') if account_id is None else [
        steam_root(home)/'userdata'/str(account_id)/'config/shortcuts.vdf']
    for file in files:
        try:
            values = binary_vdf(file.read_bytes()).get('shortcuts', {})
            for item in values.values():
                if not isinstance(item, dict):
                    continue
                name = item.get('appname', ''); exe = item.get('exe', '').strip()
                start = item.get('startdir', '').strip('" ')
                match = re.match(r'"([^"\n]+)"|([^\s]+)', exe)
                executable = (match.group(1) or match.group(2)) if match else ''
                # Prefer the game executable's actual parent to launcher working directories.
                root = Path(executable).parent if executable.lower().endswith('.exe') else Path(start)
                if not name or not root.is_absolute() or not root.is_dir():
                    continue
                appid = str(item.get('appid') or (zlib.crc32((exe+name).encode()) | 0x80000000))
                if appid not in found:
                    found[appid] = dict(appid=appid, name=name, path=str(root.resolve()), build='',
                                        source='shortcut', shortcut_launch=item.get('launchoptions',''))
        except (OSError, ValueError, KeyError, struct.error):
            continue
    return list(found.values())


def launch_options(home, appid, account_id=None):
    """Never infer the active user from a file timestamp or another account."""
    if not re.fullmatch(r'[1-9][0-9]{0,9}', str(account_id)) or int(account_id) > 0xffffffff:
        return None
    if not re.fullmatch(r'[1-9][0-9]{0,9}', str(appid)):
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
