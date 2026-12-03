# Shot list for the Nexus page

What to film during the headset check. The cut list `cuts.tsv` turns these clips into the Nexus media.

## Before you start

- `tools/deploy.sh` (both installs get the current build).
- Record the game's desktop window with OBS: 1920x1080, 60 fps, MP4, game sound on.
- Mod Menu: **Debug Logging** on. Then the game log shows whether a slam counted.
- Arena or any lit map. Enemies with one-handed swords or axes read best on camera.
- Keep your head steady while filming. The desktop view follows your head.

## Clips

Save each clip as `release/raw/<name>.mp4`. Several takes per clip are fine: name them `wall-2.mp4` and so on and pick the best one.

| File | What to show | Used for |
|---|---|---|
| `wall.mp4` | Grab the wrist, slam the hand into a wall twice, the sword drops. Wall and sword both in view. | Thumbnail, header, grab and "dropped" shots, GIF |
| `floor.mp4` | Same, slam the hand down onto the floor. | Still, GIF |
| `crate.mp4` | Same, slam the hand onto a crate or barrel. | Still |
| `regrab.mp4` | After a disarm, the enemy tries to pick the sword up again and it falls out of the hand. | GIF |
| `menu.mp4` | The book: Mods, Slam Disarm, the settings list. | Mod Menu shot |
| `showcase.mp4` | 30 to 60 s of real fighting with a few slam disarms. Weapon grab and forearm grab too, if they work well. | YouTube video |

## After filming

1. `tools/nexus-media.sh sheet release/raw/wall.mp4 1` gives contact sheets with the time on each frame.
2. Put the times into `release/nexus/cuts.tsv`.
3. `tools/nexus-media.sh batch release/nexus/cuts.tsv` writes everything to `release/media/`.
4. `tools/release_check.py` says what is still missing for the release.
