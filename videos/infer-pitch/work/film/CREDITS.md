# Credits: Infer pitch film

## Type

- Source Serif 4, Instrument Sans and DM Mono, all under the SIL Open Font License 1.1 (licence texts in `public/fonts/OFL-*.txt`).

## Sound

The audio files are not committed. Fetch them on a machine that can reach the sources with `node scripts/sfx.mjs` (see the header of `src/films/main/sound.tsx`), then run `node scripts/sfx.mjs credits` to refresh this list from what was actually fetched.

### Music

- "Silver Lining" by Michael Ramir C., Mixkit, Mixkit free music licence. https://mixkit.co/free-stock-music/discover/silver-lining-1191/
  - Used as the bed (`public/music/silver.mp3`) and, band-limited, as the hold music (`public/music/silver-hold.mp3`).

### Sound effects

| File | Title | Source | Licence | Page |
|---|---|---|---|---|
| mixkit-3124.wav | Modern technology select | Mixkit | Mixkit sound effects licence | https://mixkit.co/free-sound-effects/click/ |
| mixkit-1125.wav | Typewriter soft click | Mixkit | Mixkit sound effects licence | https://mixkit.co/free-sound-effects/click/ |
| mixkit-1530.wav | Paper slide | Mixkit | Mixkit sound effects licence | https://mixkit.co/free-sound-effects/paper/ |
| kenney-interface-tick_001.ogg | Interface Sounds: tick 001 | Kenney | CC0 | https://opengameart.org/content/interface-sounds |
| kenney-interface-click_001.ogg | Interface Sounds: click 001 | Kenney | CC0 | https://opengameart.org/content/interface-sounds |
| kenney-interface-bong_001.ogg | Interface Sounds: bong 001 | Kenney | CC0 | https://opengameart.org/content/interface-sounds |
| kenney-rpg-cloth1.ogg | RPG Audio: cloth1 | Kenney | CC0 | https://opengameart.org/content/50-rpg-sound-effects |
| kenney-rpg-cloth4.ogg | RPG Audio: cloth4 | Kenney | CC0 | https://opengameart.org/content/50-rpg-sound-effects |

The phone-ring trill at f0 is switched off (`RING = false` in `sound.tsx`): the catalogue has no ring sound.
