# Gundam 0079: The War for Earth (PlayStation) — English Translation

An English fan translation of *Kidou Senshi Gundam 0079: The War for Earth* (Bandai / Presto Studios, 1997,
SLPS-00815 / SLPS-00816, two discs) for the Sony PlayStation, by **shadwolf-labs**. The game is an interactive movie with
live actors and computer graphics that retells the start of the Mobile Suit Gundam story, with a Japanese voice track.

**Also known as:** Mobile Suit Gundam 0079: The War for Earth, Kidou Senshi Gundam 0079. **Platform:** PlayStation (PS1 / PSX).

**Current version: 1.0** (23 December 2026). Download it from [Releases](../../releases/latest).

## Screenshots

![Title screen](screenshots/title.png)
![Char asks Garma for the Thor Cannon](screenshots/thor_cannon.png)

![Char and Garma](screenshots/char_garma.png)
![White Base under attack](screenshots/white_base.png)

![The forces gather at Odessa](screenshots/odessa.png)

## Translated

- English subtitles for the Japanese voices in the opening and all seven Parts. The game draws them over the movies as
  they play; the movies themselves are not changed, so the patches are small
- The Gundam History pages, the Options help, the Controls page and the game-over screens
- Character names in the credits, matched to the official English names
- "Translation by shadwolf-labs" on the title screen

Names follow the official English names of Mobile Suit Gundam (Amuro Ray, Char Aznable, Bright Noa, Garma Zabi, White Base,
Jaburo, Principality of Zeon ...), not those of the English PC version.

## Patching

One patch per disc. Only Track 1 of each disc is patched; Track 2 (music) stays as it is.

| Your copy (Redump) | Patch |
|---|---|
| `Gundam 0079 - The War for Earth (Japan) (Disc 1) (Track 1).bin` | `Gundam.0079.-.The.War.for.Earth.Japan.Disc.1.Track.1.English.1.0.xdelta` |
| `Gundam 0079 - The War for Earth (Japan) (Disc 2) (Track 1).bin` | `Gundam.0079.-.The.War.for.Earth.Japan.Disc.2.Track.1.English.1.0.xdelta` |

Apply each patch with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or another xdelta patcher. Give the
patched file the name your `.cue` expects, next to Track 2, and load the `.cue`. Patch both discs: the game asks for disc 2
during the story. If the patcher reports a wrong checksum, your copy is not the Redump dump.

Checksums of Track 1:

| File | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| Disc 1, original | 450,368,016 | 35544323 | c243764650a156e870c12d07c6dc3450 | b025865d449408e5ac9c51b1b210bc020aad763d |
| Disc 1, English 1.0 | 450,368,016 | 673761A7 | d34272d5c8861d89a56e6eabdcdb6439 | 8ec583f2d596ceefeb307b57c35f3c4c608595a1 |
| Disc 2, original | 385,657,440 | 518A161E | a246b8fd2257447aa5922b50eb99123e | bd43267185aac7381866f127da4c9388c1fbbf22 |
| Disc 2, English 1.0 | 385,657,440 | A253702D | 53906fd07311f3ddbb6717408e6fb487 | 15122b4c41fa940043c24ba83abd66aac2562291 |

The patched game is meant to run on a real PlayStation; it was tested in PCSX-Redux and DuckStation.

Reports are welcome in [Issues](../../issues).

## Source

[`tools/`](tools/) holds the tools used for the translation (Python 3, Pillow) and [`script/`](script/) the English text. No game
data is included. [`NOTES.md`](NOTES.md) describes the game's formats and how the subtitles work.

## Credits

Translation, tools and testing by shadwolf-labs. Fonts: DejaVu (Bitstream Vera licence), Cabin (SIL Open Font Licence) and the
X11 misc-fixed 6x12 font (public domain), see [`tools/fonts`](tools/fonts).

Gundam © Sotsu / Sunrise. Game © Bandai / Presto Studios. This is an unofficial fan translation, not affiliated with the rights
holders. Please own the original game.
