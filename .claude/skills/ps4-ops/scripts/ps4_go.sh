#!/bin/sh
# ps4_go.sh DEST  (Linux/GNOME host shell; chiaki-ng stream open and focused, console on its SYSTEM UI)
# Jumps to a named screen of PS4 firmware 13.02 (Spanish UI) and saves a view of it (see ps4_view.sh).
# READ-ONLY by construction: it only opens screens. It never presses Cross on a checkbox or on Power,
# Initialization, account, update or "add" actions.
#
#   ps4_go.sh --list          print every destination
#   ps4_go.sh network-status  e.g. open Settings > Network > View connection status
#
# How it anchors: `home` presses Circle 6 times (the system home screen ignores it). `settings` then opens the
# function bar, goes to its far left (PlayStation Plus) and 8 to the right (Settings), so it never depends on where
# the bar remembered the cursor. Inside Settings it presses Up 24 times (the list does not wrap) and then Down N-1.
# Do NOT run it while a game or app is in front: Circle and the arrows would reach that app.
HERE=$(cd "$(dirname "$0")" && pwd)
# PS4_KEYS_CMD / PS4_VIEW_CMD replace the key sender and the picture step (the tests use them; normal use does not).
V=${PS4_VIEW_CMD:-"sh $HERE/ps4_view.sh"}
K=${PS4_KEYS_CMD:-"python3 -I $HERE/gnome_keys.py"}
export GAP=${GAP:-0.5}

# Settings list position (1 = top), firmware 13.02 Spanish. Re-check after a firmware update.
idx() { case "$1" in
  guide) echo 1;; device-data) echo 2;; accessibility) echo 3;; accounts) echo 4;; parental) echo 5;;
  login) echo 6;; network) echo 7;; notifications) echo 8;; devices) echo 9;; storage) echo 10;;
  themes) echo 11;; savedata) echo 12;; sound) echo 13;; sharing) echo 15;;
  mobile-app) echo 16;; remote-play) echo 17;; video) echo 18;; datetime) echo 19;; language) echo 20;;
  power) echo 21;; system) echo 22;; *) echo 0;; esac; }

enter_settings() {   # from the system home screen
  $K back*6 sleep:1 up sleep:1 left*10 right*8 return sleep:2 >/dev/null
}
open_menu() {        # open_menu NAME [extra keys after Cross]
  n=$(idx "$1"); [ "$n" -gt 0 ] || { echo "unknown settings entry: $1" >&2; exit 2; }
  d=$((n-1)); shift
  enter_settings
  $K up*24 down*$d return sleep:2 "$@" >/dev/null
}

case "$1" in
  --list|"") cat <<'EOF'
home                 system home screen (does nothing else)
settings             Settings main list
bar                  the function bar (notifications ... Settings, Power) at its leftmost item
retroarch            home row with the cursor on the RetroArchV tile (does NOT launch it)
network              Settings > Network   (cursor starts on the "Connect to the Internet" CHECKBOX: never press Cross there)
network-status       Settings > Network > View connection status (IP, band, signal, DNS)
power                Settings > Power Save Settings
power-rest           ... > Set features available in rest mode (Stay connected to the Internet, Enable turning on from network)
system               Settings > System
system-info          ... > System Information (firmware, IP, MACs)
auto-downloads       ... > Automatic downloads (shows the 4 update/featured checkboxes; does not toggle)
storage              Settings > Storage
storage-system       ... > System storage (apps, captures, saved data, FREE SPACE)
datetime             Settings > Date and time
remote-play          Settings > Remote Play connection settings
notifications | devices | sound | language | accessibility | video | themes | savedata | sharing | mobile-app | accounts | login | guide | device-data
                     the matching Settings entry (screen only)
NOT provided on purpose: System Software Update (standing owner rule: never update the console), Initialization, parental controls, power menu.
EOF
  exit 0;;
  home)            $K back*6 sleep:1 >/dev/null ;;
  settings)        enter_settings; $K up*24 >/dev/null ;;
  bar)             $K back*6 sleep:1 up sleep:1 left*10 >/dev/null ;;
  retroarch)       $K back*6 sleep:1 down >/dev/null; $K left*20 right*3 >/dev/null ;;   # leftmost tile is Store; 4th tile = RetroArchV, see SKILL.md
  network-status)  open_menu network down*4 return sleep:2 ;;
  power-rest)      open_menu power down return sleep:2 ;;
  system-info)     open_menu system return sleep:2 ;;
  auto-downloads)  open_menu system down return sleep:2 ;;
  storage-system)  open_menu storage return sleep:2 ;;
  remote-play-add) echo "Add Device cannot be opened through Remote Play (the console refuses: 'No se puede utilizar esta función durante el Uso a distancia'). The person opens it on the console itself." >&2; exit 2 ;;
  *)               open_menu "$1" ;;
esac
$V
