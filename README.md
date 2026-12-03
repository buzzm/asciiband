asciiband
============

Textual multi-instrument music "chart" to GM MIDI generator 

Introduction
============

Tabs are tabs, regular music notation is (obviously) full featured but tedious.
I wanted a way to quickly work up multi-instrument music notation to share
ideas with folks.  asciiband is the result.

Here is a simple example (note the bars and whitespace do not have to line up):
```
HH     | x x x x x x x x | x x x x x x x x | x x x x x x x x | x x x x x x x x |
SNARE  | . . x . . . x . | . . x . . . x . | . . x . . . x . | . . x . . . x . |
KICK   | x . . . x . . . | . x . . x . . . | . x . . x . . . | . x . . x x . . |
BASS   | E1 - . . E . . G# | - . . . G# . . B | - . . . B . . F# | - . . . F# . . . |
GUITAR | E5 . E . E E . G#m | - . G#m . G#m G#m . B | - . B . B B . F# | - . F# . F# F# . . |
```

Of note, each "mission critical" drum piece gets a line just like the
melodic instruments.

`asciiband.py output.mid` will create a GM MIDI file that can be played on any
MIDI renderer.  GarageBand, midplay, etc. etc.

##  Marks

##  Global Parameters

The usage guide has a complete list but important ones are:
BPM:  The bpm eg 120
TIME: Time signature e.g. 4/4, 6/8, 7/4, etc.
GRID: How to interpret each mark in a line.

##  Sections

Songs are made up of sections so except for the most basic of uses, you will
use sections.

```
SECTION TOP
HH     | x x x x x x x x | x x x x x x x x | x x x x x x x x | x x x x x x x x |
SNARE  | . . x . . . x . | . . x . . . x . | . . x . . . x . | . . x . . . x . |
KICK   | x . . . x . . . | . x . . x . . . | . x . . x . . . | . x . . x x . . |
BASS   | E2 . . . E . . G# | - . . . G# . . B | - . . . B . . F# | - . . . F# . . . |
GUITAR | E5 . E . E E . G#m | - . G#m . G#m G#m . B | - . B . B B . F# | - . F# . F# F# . . |

