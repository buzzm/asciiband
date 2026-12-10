#!/usr/bin/env bash
# mkmp3.sh -- render asciiband scores (or any MIDI files) to MP3 with FluidSynth.
#
#   ./mkmp3.sh examples/money.txt ~/sf/GeneralUser-GS.sf2   writes examples/money.mid and examples/money.mp3
#   SOUNDFONT=~/sf/GeneralUser-GS.sf2 ./mkmp3.sh song.txt    the SoundFont from the environment
#   ./mkmp3.sh song.mid                                       a MIDI file: just the MP3
#   ./mkmp3.sh -o examples/audio examples/*.txt               several at once, written to a folder
#
# usage: mkmp3.sh [-o DIR] FILE... [SOUNDFONT]
#   FILE       a score (.txt) or a MIDI file (.mid); a score is rendered to
#              MIDI first.
#   SOUNDFONT  a .sf2 or .sf3 file; if none is given, $SOUNDFONT.
#   -o DIR     write the .mid and .mp3 files to DIR (created if needed)
#              instead of next to each input.
#
# Needs fluidsynth, ffmpeg (with libmp3lame) and a General MIDI SoundFont.
# MP3s are VBR quality 5 (about 130 kbps), plenty for GM instruments.
#
# Why the trim: FluidSynth renders until every note has died away completely,
# and with some SoundFonts (GeneralUser GS, for one) drums such as toms fade
# below hearing but keep "sounding" for many seconds. The WAV then ends in a
# long silent tail. ffmpeg removes silence from the end only (reverse, trim
# the start, reverse back), so rests at the start or in the middle stay.
set -euo pipefail

usage() { echo "usage: $0 [-o DIR] FILE... [SOUNDFONT]  (or set SOUNDFONT)" >&2; exit 2; }
fail() { echo "$0: $*" >&2; exit 2; }

out=
while getopts o: opt; do
    case $opt in
        o) out=$OPTARG ;;
        *) usage ;;
    esac
done
shift $((OPTIND-1))

sf=${SOUNDFONT:-}; files=()
for a in "$@"; do
    case $a in
        *.sf2|*.sf3|*.SF2|*.SF3) sf=$a ;;
        *) files+=("$a") ;;
    esac
done
[ ${#files[@]} -ge 1 ] || usage
[ -n "$sf" ] || fail "no SoundFont: give a .sf2/.sf3 file, or set SOUNDFONT"
[ -f "$sf" ] || fail "$sf: no such SoundFont"
for f in "${files[@]}"; do [ -f "$f" ] || fail "$f: no such file"; done
for tool in fluidsynth ffmpeg; do
    command -v "$tool" >/dev/null || fail "$tool not found (install it, e.g. brew install $tool or apt install $tool)"
done
[ -z "$out" ] || mkdir -p "$out"

here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/mkmp3.XXXXXX")
trap 'rm -rf "$tmp"' EXIT

for in in "${files[@]}"; do
    base=${in%.*}
    [ -z "$out" ] || base=$out/$(basename "$base")
    case $in in
        *.mid|*.midi) mid=$in ;;
        *) mid=$base.mid; python3 "$here/asciiband.py" "$in" -o "$mid" >/dev/null ;;
    esac
    # -n: no MIDI input, -i: no interactive shell, -F: render to a file as
    # fast as possible. </dev/null so it never sits waiting for keyboard input.
    rm -f "$tmp/out.wav"
    fluidsynth -ni -F "$tmp/out.wav" -r 44100 "$sf" "$mid" </dev/null >/dev/null
    [ -s "$tmp/out.wav" ] || fail "fluidsynth wrote no audio for $mid"
    ffmpeg -v error -y -i "$tmp/out.wav" \
        -af "areverse,silenceremove=start_periods=1:start_threshold=-60dB,areverse" \
        -codec:a libmp3lame -q:a 5 "$base.mp3"
    echo "$base.mp3"
done
