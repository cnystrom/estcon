# Web play: install on a Linux server (systemd + Caddy)

The web server is `python3 -m estcon web`: standard library only. The page uses
xterm.js (MIT), which is not in this repository; download `@xterm/xterm` 5.5.0
from npm and put `lib/xterm.js`, `css/xterm.css` and `LICENSE` in the `--vendor`
directory (here `/opt/estcon-vendor/xterm`).

1. `useradd --system --home /var/lib/estcon --shell /usr/sbin/nologin estcon`
2. Code in `/opt/estcon` (root-owned; the `estcon` package directory inside it).
3. `install -d -o estcon -g estcon -m 0750 /var/lib/estcon /var/lib/estcon/web`, then as `estcon`:
   `PYTHONPATH=/opt/estcon python3 -m estcon new /var/lib/estcon/game --players 9`
4. `/etc/estcon/web.env` from `web.env.example` (root:root 0600).
5. Copy `estcon-web.service`, `estcon-maint.service`, `estcon-maint.timer` to
   `/etc/systemd/system/`, then `systemctl daemon-reload && systemctl enable --now estcon-web estcon-maint.timer`.
6. Add `Caddyfile.snippet` to the site block, `caddy validate`, `systemctl reload caddy`.
7. Test notice: `sudo systemd-run --quiet --wait --pipe -p User=estcon -p EnvironmentFile=/etc/estcon/web.env -p Environment=PYTHONPATH=/opt/estcon /usr/bin/python3 -m estcon webadmin --state /var/lib/estcon/web --test-notice`

Accounts: `python3 -m estcon webadmin --state /var/lib/estcon/web --list` or `--delete NAME`
(deleting a sign-in leaves the empire; signing up again with the same name takes it back).
