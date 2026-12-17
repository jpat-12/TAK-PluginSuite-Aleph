#!/usr/bin/env python3
"""Keep Aleph's site block in infra-TAK's Caddyfile — on any infra-TAK version.

infra-TAK rewrites /etc/caddy/Caddyfile from scratch whenever a module is deployed, but since
v0.2.0 it carries everything below "# --- User-added blocks (do not remove) ---" over into the
new file. So the block goes below that marker (the marker is added if missing). On v0.1.x,
which has no marker, the aleph-tak-heal.path unit re-runs `ensure` after every rewrite.

Stdlib only: this runs under the system python3, and inside the console process (hook), never
in Aleph's venv.

    aleph_caddy.py ensure  [--reload] [--caddyfile F] [--console-dir D] [--aleph-data D] [--domain H]
    aleph_caddy.py remove  [--reload] [--caddyfile F]
    aleph_caddy.py host    [--console-dir D] [--aleph-data D] [--domain H]
"""

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import time

BEGIN = "# >>> aleph-tak (managed by TAK-PluginSuite-Aleph — edits here are overwritten)"
END = "# <<< aleph-tak"
USER_BLOCKS_MARKER = "# --- User-added blocks (do not remove) ---"
DEFAULT_CADDYFILE = "/etc/caddy/Caddyfile"
DEFAULT_ALEPH_DATA = "/opt/aleph-tak/data"
CONSOLE_DIRS = ("/opt/infra-TAK", "/opt/infra-tak", "/root/infra-TAK", "/root/infra-tak")


def find_console_dir():
    for directory in CONSOLE_DIRS + (os.path.expanduser("~/infra-TAK"), os.path.expanduser("~/infra-tak")):
        if os.path.isfile(os.path.join(directory, "app.py")):
            return directory
    return None


# Every value that reaches the Caddyfile must match one of these. Some come from the service's
# own config.json (writable by the aleph-tak user and, for public_url, by the web admin page),
# and this script runs as root — so a value with a newline or brace could add Caddy directives.
_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
_PORT = r"(?:[1-9][0-9]{0,3}|[1-5][0-9]{4}|6[0-4][0-9]{3}|65[0-4][0-9]{2}|655[0-2][0-9]|6553[0-5])"
HOST_RE = re.compile(rf"(?=[A-Za-z0-9.-]{{1,253}}(?::[0-9]+)?$){_LABEL}(?:\.{_LABEL})*(?::{_PORT})?")
UPSTREAM_RE = re.compile(rf"(?:{_LABEL}(?:\.{_LABEL})*|\[[0-9A-Fa-f:.]{{2,45}}\]):{_PORT}")


def valid_host(value):
    return isinstance(value, str) and HOST_RE.fullmatch(value) is not None


def valid_upstream(value):
    return isinstance(value, str) and UPSTREAM_RE.fullmatch(value) is not None


def _open_regular(path, flags, trusted_owner):
    """Open without following a symlink; refuse anything but a plain, singly-linked file.
    trusted_owner: also refuse files not owned by root (or by us, for unprivileged tests)."""
    fd = os.open(path, flags | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0))
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise OSError(f"{path} is not a regular file")
        if trusted_owner and hasattr(os, "geteuid") and info.st_uid not in (0, os.geteuid()):
            raise OSError(f"{path} is not owned by root")
    except BaseException:
        os.close(fd)
        raise
    return fd


def read_json(path, trusted_owner=False):
    try:
        with os.fdopen(_open_regular(path, os.O_RDONLY, trusted_owner), encoding="utf-8") as stream:
            value = json.load(stream)
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def aleph_host(console_dir=None, aleph_data=DEFAULT_ALEPH_DATA, override=None):
    """Same rule as infra-TAK's _get_service_domain: `aleph_domain` override (a bare label gets
    the base FQDN appended), else aleph.<fqdn>.
    The result is None unless it is a plain hostname[:port] (see HOST_RE)."""
    settings = read_json(os.path.join(console_dir, ".config", "settings.json"), trusted_owner=True) if console_dir else {}
    fqdn = str(settings.get("fqdn") or "").strip()
    custom = str(override or settings.get("aleph_domain") or "").strip()
    if custom:
        host = custom if "." in custom or not fqdn else f"{custom}.{fqdn}"
    elif fqdn:
        host = f"aleph.{fqdn}"
    else:
        public = str(read_json(os.path.join(aleph_data, "config.json")).get("public_url") or "")
        host = public.split("://", 1)[-1].strip("/")
    return host if valid_host(host) else None


def upstream(aleph_data=DEFAULT_ALEPH_DATA):
    """The service's listen address, or the default if it is missing or not a plain host:port."""
    listen = read_json(os.path.join(aleph_data, "config.json")).get("listen")
    return listen if valid_upstream(listen) else "127.0.0.1:8781"


def block(host, target):
    # Not behind Authentik forward_auth on purpose: ATAK authenticates with Aleph bearer tokens,
    # browsers with signed links, and /admin with the console's SSO — forward_auth would lock
    # out the phones. Long timeouts: package downloads over field LTE can take many minutes.
    if not valid_host(host):
        raise ValueError(f"refusing to write Caddy site address {host!r}: not a plain hostname[:port]")
    if not valid_upstream(target):
        raise ValueError(f"refusing to write Caddy upstream {target!r}: not host:port")
    return "\n".join([
        BEGIN,
        f"{host} {{",
        "    encode gzip",
        "    request_body {",
        "        max_size 4MB",
        "    }",
        f"    reverse_proxy {target} {{",
        "        transport http {",
        "            read_timeout 1h",
        "            write_timeout 1h",
        "        }",
        "    }",
        "}",
        END,
    ])


def strip(text):
    while BEGIN in text and END in text:
        start = text.index(BEGIN)
        stop = text.index(END, start) + len(END)
        text = text[:start].rstrip("\n") + "\n" + text[stop:].lstrip("\n")
    return text


def ensure(text, new_block):
    text = strip(text).rstrip("\n")
    if USER_BLOCKS_MARKER not in text:
        text += "\n\n" + USER_BLOCKS_MARKER
    return text + "\n\n" + new_block + "\n"


def _validate():
    caddy = shutil.which("caddy")
    if not caddy:
        return True, "caddy binary not found; skipped validation"
    result = subprocess.run([caddy, "validate", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile"],
                            capture_output=True, text=True, timeout=60)
    return result.returncode == 0, (result.stdout + result.stderr)[-2000:]


def write_and_reload(path, new_text, reload):
    with open(path, encoding="utf-8") as stream:
        old_text = stream.read()
    if old_text == new_text:
        return "unchanged"
    backup = f"{path}.aleph-bak-{time.strftime('%Y%m%d-%H%M%S')}"
    shutil.copy2(path, backup)
    with open(path, "w", encoding="utf-8") as stream:
        stream.write(new_text)
    if not reload:
        return "written"
    ok, output = _validate()
    if ok:
        ok = subprocess.run(["systemctl", "reload", "caddy"], capture_output=True, timeout=60).returncode == 0
        output = output if ok else "systemctl reload caddy failed"
    if not ok:
        shutil.copy2(backup, path)
        subprocess.run(["systemctl", "reload", "caddy"], capture_output=True, timeout=60)
        raise RuntimeError(f"Caddy rejected the Aleph block; restored {backup}.\n{output}")
    return "reloaded"


def update_public_url(aleph_data, host):
    """Point the service's signed links at the public host, unless an admin already chose one.

    The data dir belongs to the service user and this runs as root, so never follow a symlink
    or hard link there: write the existing file in place through a checked descriptor, or
    create a new one exclusively."""
    path = os.path.join(aleph_data, "config.json")
    if not valid_host(host) or not os.path.isdir(aleph_data) or os.path.islink(aleph_data):
        return
    try:
        fd = _open_regular(path, os.O_RDWR, trusted_owner=False)
    except FileNotFoundError:
        fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o640)
    except OSError as error:
        print(f"[aleph-tak] public_url not set: {error}", file=sys.stderr)
        return
    with os.fdopen(fd, "r+", encoding="utf-8") as stream:
        try:
            config = json.loads(stream.read() or "{}")
        except ValueError:
            return
        if not isinstance(config, dict) or config.get("public_url"):
            return
        config["public_url"] = f"https://{host}"
        stream.seek(0)
        stream.truncate()
        json.dump(config, stream, indent=2)
        owner = os.stat(aleph_data)
        try:
            os.fchown(stream.fileno(), owner.st_uid, owner.st_gid)
        except (AttributeError, PermissionError):
            pass


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("ensure", "remove", "host"))
    parser.add_argument("--caddyfile", default=DEFAULT_CADDYFILE)
    parser.add_argument("--console-dir", default=None)
    parser.add_argument("--aleph-data", default=DEFAULT_ALEPH_DATA)
    parser.add_argument("--domain", default=None)
    parser.add_argument("--reload", action="store_true")
    args = parser.parse_args(argv)
    console_dir = args.console_dir or find_console_dir()
    host = aleph_host(console_dir, args.aleph_data, args.domain)

    if args.action == "host":
        print(host or "")
        return 0 if host else 1
    if not os.path.isfile(args.caddyfile):
        print(f"[aleph-tak] {args.caddyfile} not found — deploy Caddy in infra-TAK first, then re-run.")
        return 2
    with open(args.caddyfile, encoding="utf-8") as stream:
        text = stream.read()
    if args.action == "remove":
        print(f"[aleph-tak] caddy: {write_and_reload(args.caddyfile, strip(text), args.reload)}")
        return 0
    if not host:
        print("[aleph-tak] No valid hostname from infra-TAK settings or --domain; set the base FQDN on the Caddy page.")
        return 3
    try:
        new_block = block(host, upstream(args.aleph_data))
    except ValueError as error:
        print(f"[aleph-tak] {error}", file=sys.stderr)
        return 4
    print(f"[aleph-tak] caddy {host}: {write_and_reload(args.caddyfile, ensure(text, new_block), args.reload)}")
    update_public_url(args.aleph_data, host)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RuntimeError as error:
        print(f"[aleph-tak] {error}", file=sys.stderr)
        sys.exit(1)
