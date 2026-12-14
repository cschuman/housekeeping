#!/usr/bin/env bash
# Install statecards for the current oddbox user: a systemd user timer that cards the given
# bucket folders every night. Run it as each user (corey, oddmind, diagonal) from a copy of
# this folder; it needs no sudo.
#
#   ./install.sh 03:30 ~/work/fun ~/work/family ~/work/shop      # corey
#   ./install.sh 04:00 ~/work                                     # oddmind, diagonal
#
# Undo: systemctl --user disable --now statecards.timer; rm ~/.config/systemd/user/statecards.*
set -euo pipefail
[ "$#" -ge 2 ] || { echo "usage: install.sh HH:MM ROOT [ROOT...]" >&2; exit 2; }
at="$1"; shift
here="$(cd "$(dirname "$0")" && pwd)"
[ -s "$HOME/.config/oddbox-llm/key" ] || { echo "no gate key at ~/.config/oddbox-llm/key" >&2; exit 1; }

mkdir -p "$HOME/.local/bin" "$HOME/.config/systemd/user" "$HOME/.local/state/statecards"
install -m 755 "$here/statecards" "$HOME/.local/bin/statecards"

roots=""
for r in "$@"; do roots="$roots $(cd "$r" && pwd)"; done

printf '%s\n' \
  "[Unit]" \
  "Description=statecards: nightly where-you-left-off cards from the local model" \
  "" \
  "[Service]" \
  "Type=oneshot" \
  "Environment=PATH=/usr/local/bin:/usr/bin:/bin:$HOME/.local/bin" \
  "ExecStart=$HOME/.local/bin/statecards$roots" \
  "StandardOutput=append:$HOME/.local/state/statecards/run.log" \
  "StandardError=append:$HOME/.local/state/statecards/run.log" \
  "Nice=10" \
  > "$HOME/.config/systemd/user/statecards.service"

printf '%s\n' \
  "[Unit]" \
  "Description=statecards nightly at $at" \
  "" \
  "[Timer]" \
  "OnCalendar=*-*-* $at:00" \
  "Persistent=true" \
  "" \
  "[Install]" \
  "WantedBy=timers.target" \
  > "$HOME/.config/systemd/user/statecards.timer"

systemctl --user daemon-reload
systemctl --user enable --now statecards.timer
systemctl --user list-timers statecards.timer --no-pager | head -3
linger="$(loginctl show-user "$USER" -p Linger --value 2>/dev/null || echo unknown)"
echo "linger=$linger (must be yes for the timer to fire while $USER is logged out)"
