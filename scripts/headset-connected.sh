#!/bin/bash
# Exit 0 (and print "connected: <device>") if the default audio output looks like a
# headset or earbuds; exit 1 (and print "not connected") otherwise.
#
# Detection is a case-insensitive keyword match on the output device's name
# (airpods, beats, bluetooth, headphone, headset, earbuds). A Bluetooth device
# whose name has none of these words (e.g. "Sony WH-1000XM5") reads as "not
# connected", and a wired output named "Headphones" reads as connected.
#
# macOS only: it reads `system_profiler SPAudioDataType`. On any other system
# that command is missing, the output is empty, and the script fails closed
# ("not connected", exit 1). It is used by the Voice section of CLAUDE.md to
# decide whether to speak, and is installed to ~/.claude/scripts/.
out=$(system_profiler SPAudioDataType 2>/dev/null | awk '
  /^        [^ ].*:$/ { name=$0; sub(/^ +/,"",name); sub(/:$/,"",name); transport="" }
  /Transport:/ { transport=$2 }
  /Default Output Device: Yes/ { print name "|" transport }
')
if echo "$out" | grep -qiE 'airpods|beats|bluetooth|headphone|headset|earbuds'; then
  echo "connected: ${out%%|*}"; exit 0
fi
echo "not connected"; exit 1
