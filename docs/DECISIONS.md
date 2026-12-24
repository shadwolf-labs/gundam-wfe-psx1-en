# Decisions

User decisions are in docs/PLAN.md ("Decisions made by the user"). Decisions taken while working
unattended go here, each with how to reverse it.

## 2026-12-23 (unattended)
- **Subtitles are drawn over the movie by the game itself** (user's rule); the text block sits in 150 blank sectors at the end of track 1.
  Reverse: build without tools/moviesubs.py.
- **Black box** behind a subtitle only where the movie has its own text at the bottom (opening credits, some cockpit displays).
  Reverse: remove "[box]" in script/movies.json.
- **Title credit**: "TRANSLATION BY SHADWOLF-LABS" is a fifth line above the four copyright lines on the main menu, in the same small
  capitals; the copyright lines moved closer together, none removed. Reverse: drop title() in tools/pictures.py.
- **English names in the credits** corrected to the glossary: Char Aznabull -> Char Aznable, Duke Jose / Ryu Hosey -> Ryu Jose,
  Zak Pilot -> Zaku Pilot. Actors' names untouched. Reverse: drop credits() in tools/pictures.py.
- **HISTORY pages** shortened a little where the English would not fit the panel. Texts: script/pictures.json.
- **"SIDE 3 - DUCHY OF ZEON"** is burned into PART7 (about 222-228 s) in the original's own English. Left as it is; our subtitles say
  Principality of Zeon. Could be covered with a black box if the user prefers.
- **Anime-trained Whisper** (litagin/anime-whisper, 1.5 GB, data files only) downloaded to D:\Claude\_warforearth_tmp\models, because the user's
  rule names that model. Reverse: delete the folder.

- 2026-12-23 (user): leave the "Duchy of Zeon" caption; keep "Ensign Doty"; the user will choose another repository name; subtitles stay an overlay, movies never re-encoded.
- 2026-12-23 (user): repository name is github.com/shadwolf-labs/gundam-wfe-psx1-en.
