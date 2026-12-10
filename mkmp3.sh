#!/usr/bin/env bash
# mkmp3.sh -- render an asciiband score (or any MIDI file) to MP3 with FluidSynth.
#
#   ./mkmp3.sh examples/money.txt ~/sf/GeneralUser-GS.sf2   writes examples/money.mid and examples/money.mp3
#   SOUNDFONT=~/sf/GeneralUser-GS.sf2 ./mkmp3.sh song.txt    the SoundFont from the environment
#   ./mkmp3.sh song.mid                                       a MIDI file: just the MP3
#
# Needs fluidsynth, ffmpeg (with libmp3lame) and a General MIDI SoundFont
# (.sf2 or .sf3). The MP3 is written next to the input, with the same name.
#
# Why the trim: FluidSynth renders until every note has died away completely,
# and with some SoundFonts (GeneralUser GS, for one) drums such as toms fade
# below hearing but keep "sounding" for many seconds. The WAV then ends in a
# long silent tail. ffmpeg removes silence from the end only (reverse, trim
# the start, reverse back), so rests at the start or in the middle stay.
set -euo pipefail

usage() { echo "usage: $0 SCORE.txt|SONG.mid [SOUNDFONT]  (or set SOUNDFONT)" >&2; exit 2; }
fail() { echo "$0: $*" >&2; exit 2; }

[ $# -ge 1 ] && [ $# -le 2 ] || usage
in=$1
sf=${2:-${SOUNDFONT:-}}
[ -n "$sf" ] || fail "no SoundFont: give one after the score, or set SOUNDFONT"
[ -f "$in" ] || fail "$in: no such file"
[ -f "$sf" ] || fail "$sf: no such SoundFont"
for tool in fluidsynth ffmpeg; do
    command -v "$tool" >/dev/null || fail "$tool not found (install it, e.g. brew install $tool or apt install $tool)"
done

here=$(cd "$(dirname "$0")" && pwd)
base=${in%.*}
case $in in
    *.mid|*.midi) mid=$in ;;
    *) mid=$base.mid; python3 "$here/asciiband.py" "$in" -o "$mid" >/dev/null ;;
esac

tmp=$(mktemp -d "${TMPDIR:-/tmp}/mkmp3.XXXXXX")
trap 'rm -rf "$tmp"' EXIT
# -n: no MIDI input, -i: no interactive shell, -F: render to a file as fast as
# possible. </dev/null so it can never sit waiting for keyboard input.
fluidsynth -ni -F "$tmp/out.wav" -r 44100 "$sf" "$mid" </dev/null >/dev/null
[ -s "$tmp/out.wav" ] || fail "fluidsynth wrote no audio for $mid"
ffmpeg -v error -y -i "$tmp/out.wav" \
    -af "areverse,silenceremove=start_periods=1:start_threshold=-60dB,areverse" \
    -codec:a libmp3lame -q:a 2 "$base.mp3"
echo "$base.mp3"
