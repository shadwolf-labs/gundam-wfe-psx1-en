# Technical notes - Gundam 0079: The War for Earth (PS1, SLPS-00815 / SLPS-00816)

First survey 2026-12-22 (from the Claude app, scripts in tools/survey/).

## Discs
- Disc 1: volume SLPS_00815, 206,709 sectors; Disc 2: SLPS_00816, 179,196 sectors. Track 1 MODE2/2352 data,
  Track 2 CD audio (35.8 MB, same size on both). **Both discs = Redump** (checked 2026-12-23, libretro mirror of the DAT).
- Disc 1 folders: 8BIT\ (sprites TIM), CREDITS\ (CR2*.STR credit movies + CREDTXT1-3.TIM, CRED_SPR.TIM), HISTORY\
  (CHAPHED, HIST*.TIM, TIMELINE.TIM - "history" pictures, likely Japanese text), MENU\, SOUND\ (VAB), BANDAI.STR,
  DEATH1-3.TIM, DISK2.BS, HNGRMAP.BS, PEGPRIME.DA (?), story STR movies. Types: STR 20 (366 MB), TIM 48, BS 5,
  VAB 5, DA 1 (29 MB).
- Disc 2: PART4-PART7.STR (50-100 MB each, the story movies), VR\ (VEGAS.STR + I/L/T/X .BS pictures),
  SOUND\*.VAB, PEGPRIME.DA, PAUSESPR/SCRPAT/WIN.TIM, SLPS_008.16.
- No plain Japanese text found in files (binscan: only false hits in pictures): the game is the movies
  (~30+ minutes of live-action video over both discs, estimate from ~680 MB of STR) plus a few pictures.

## Voices
- The game was made in English by Presto Studios with Western actors; the Japanese release is said to carry a
  Japanese voice track (the English one names Ryu "Duke" and Bright "Noah Bright"). **Check by listening** that
  the PS1 movies are Japanese; if they are English already, tell the user at once - the job changes completely.
- User's research (2026-12-22, from online sources incl. hardcoregaming101, TV Tropes, r/MobileSuitGundam):
  only the North American PC/Mac builds have the original English live-action audio; the Japanese releases
  (PlayStation, Pippin) dub the **original anime voice actors** over the footage, without matching lip sync.
  The English track's odd names/pronunciations ("Duke" for Ryu, "Zack" for Zaku, "Jeanne"/"Jeon" for Zeon)
  are NOT to be followed - use our Gundam glossary. Still confirm by ear on the first movie (quick check).
- Lip sync never matched in the Japanese version: time subtitles to the Japanese voice, not to the actors' lips.
- Subtitles go over the STR movies (method: Macross Plus PSX / VFX2 / Yamato PSX Game 3).

## Related English work
- The PC/Mac/Pippin releases are in English (different platform and files). Reference only.

## Discs: checksums (2026-12-23; the xdelta patches are made against these)
- Disc 1 track 1: 450,368,016 bytes, CRC32 35544323, MD5 C243764650A156E870C12D07C6DC3450. Disc 2 track 1: 385,657,440 bytes,
  CRC32 518A161E, MD5 A246B8FD2257447AA5922B50EB99123E. Track 2 (music) is the same on both: MD5 8971ff2929f7746292d08a69d6b04762.
- Free: the last 150 sectors of track 1 are blank (disc 1 LBA 191333, disc 2 LBA 163820) - our subtitle block goes there.

## Voices: Japanese, confirmed (OPENING transcript). Movies in the player: OPENING, PART1-7, VEGAS.

## Program (SLPS_008.15 = SLPS_008.16, byte for byte)
- Loads at $80040000, size $42000, entry $80062030, gp $80081ABC, BSS $80081B78-$801A9DDC, stack $801FFFF0.
  $80010000-$80040000 is never used (zero in dumps at boot, menu, PART1): our block lives there.
- Movie table $8006E068, 32 bytes each: 0 BANDAI, 1 OPENING, 2 MENU1, 3 MENUDONE, 4-6 PART1-3, 7 PART4 (disc 1: only frames
  1-181), 8 PART4 (disc 2), 9-11 PART5-7, 12 VEGAS. 15 frames/s, 10 sectors a frame, 320x160 (menus 320x240), 24-bit screen.
- Player loop $80051C90, frame reader $80052560, strip callback $80052224 (20 strips of 16 x 160).
- Scene table $800F3D20, 20 bytes each: start (MSF), last frame, icon frame, next scenes, buttons. gp+$24 scene, gp+$2C movie,
  gp+$28 target frame. gp+$47 picks the start from table $800F49A8 (restore codes) - poke it in the menu to start at a chapter.
- PART4: same video on both discs, sound differs at about 33-45 s; disc 2's copy is the one that plays there.
- Disc swap screen $80048DE8 (DISK1/DISK2.BS, "PLEASE INSERT DISC 1/2", English already).

## Movie subtitles (tools/moviesubs.py - read its header)
- Letters are written into each decoded strip in RAM just before its upload; the movie data is untouched. Timing = movie number +
  frame number in the stream, so it follows every branch, and any CD speed.
- The game's program is changed in one place (start-up call) plus a loader in an unused library function; the loader reads the
  block and sets the two hooks. If the read fails, the game runs without subtitles.
- Tested with a timing ruler (work/ruler.json, WFE_SUBS=...) 2026-12-23: every movie on both discs in step with the picture; PCSX-Redux and
  DuckStation; CD speed 1x and 4x; real disc swap (DuckStation, .m3u + hotkey); Playback mode; pause panel lies over the subtitles.
- Pitfall met: a value loaded in a `jal` delay slot cannot be used by the first instruction of the routine (R3000 load delay):
  the first version read through garbage pointers. The routines start with a `nop`.
- script/movies.json: [start, end, "English"] in seconds of the movie file; "\n" line break; "[box]" = black box.

## Pictures (tools/pictures.py, texts in script/pictures.json)
- HISTORY pages: the game redraws only part of the panel when leaving a page, so letters must stay inside the original text's
  area (first row >= 10, right edge <= 205), else slivers stay on the timeline.
- CHAPHED: 8 highlight strips (114 x 12) are laid exactly over the list on the panel: both must have the same letter positions.

## Testing
- tools/redux.py plans (.lua); the menu takes buttons from about 530 frames after the logo state, hold LEFT/RIGHT ~6 frames (longer
  repeats). tools/ds.py = our own copy of DuckStation in D:\Claude\_warforearth_tmp (the shared one is used by other projects).
- tools/sheets.py: picture sheets of a movie with times. tools/asr_queue.py: Whisper models one at a time, gives way to others.
- Scene jumps for tests: tools/mkjump.py (Redux, disc 1 scenes), tools/savjump.py + tools/ds.py (DuckStation menu save, disc 2 scenes: swap at
  "PLEASE INSERT DISC 2"), tools/setjump.py (patches a test disc). Playback mode by poke needs gp+$45 = 1 AND gp+$124 = 4.
- Whisper on this PC's graphics card: float16 works, int8 formats fail (CUBLAS_STATUS_NOT_SUPPORTED); float32 is very slow beside other jobs.

## Checkpoint pause (Part 5)
- After the Thor Cannon blows up the game itself opens the pause panel with "NEW PASSWORD" and waits for CONTINUE. The untouched original discs do
  exactly the same (compared side by side in DuckStation, 2026-12-23): not caused by our patch. In scripted runs press circle there (at:26 in the scene 90 jump).
- tools/ds.py takes a lock: only one DuckStation run at a time, since all runs share one screenshots folder.

## Voice recognition (final method)
- tools/asr_clips.py: short clips of every line and every silent stretch, through large-v2, large-v3, large-v3-turbo and anime-whisper; doubtful places
  as tight clips (CLIPS=focus) also through kotoba. Models anime/kotoba are read from the Patlabor PSX project.
- anime-whisper gives gibberish unless run with --initial_prompt None and --reprompt False (the program adds a prompt by itself).
- Whole-movie runs miss shouted lines in battles (Gouf pilot, Garma's last words): the clip pass found 12 of them.
- VEGAS and the sound banks hold no speech (all models disagree or give nothing).
