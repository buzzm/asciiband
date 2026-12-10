Rendered examples
=================

Generated files: do not edit.  Each `NAME.mid` and `NAME.mp3` here is
`../NAME.txt` rendered by `asciiband.py` and then by `mkmp3.sh` through
[FluidSynth](https://www.fluidsynth.org) with the
[GeneralUser GS](https://schristiancollins.com/generaluser.php) SoundFont
by S. Christian Collins.  A different SoundFont, or a different
synthesizer (GarageBand, a hardware module), will sound different from
these: the MIDI files hold the notes, the SoundFont the sound.

When a score changes, render them all again, from the top of the repo:

```
./mkmp3.sh -o examples/audio $(git ls-files 'examples/*.txt') path/to/GeneralUser-GS.sf2
```
