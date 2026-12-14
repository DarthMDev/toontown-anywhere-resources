# toontown-anywhere-resources

Game resource packs (textures, models, sounds) served by Toontown: Anywhere. Private repo.
Each `phase_*.zip` is one pack; `models.zip` holds shared models.

## Texture credits

The textures in these packs come from the leaked original game art, rebuilt at higher resolution by community projects:

- **Project: Bikehorn** by Joey (toonjoey/toontown-project-bikehorn, `toontown-online` branch): original-resolution textures with hand fixes (Cashbot HQ box, Toon Hall portraits, curb seams, transparency repairs and more). No licence is published; the author asks that the work be credited and not passed off as someone else's.
- **Toontown Texture Restoration**: the source textures used for most of the other upgrades.

Our own additions (holiday cosmetics, the Lawbot Field Office, the redrawn Fish Album scroll triangles and chat chevrons) are kept as they were.

## Restoration set at Open Toontown sizes (live)

The packs are the Toontown Texture Restoration textures scaled down to the size Open Toontown's own file has
(about 1,470 textures). The textures the round chat buttons and every tree model draw with are kept at twice Open Toontown's size (up to 512 px) instead, and on the chat button sheet `gamegui_palette_4alla_3`, which the restoration has no bigger version of, the three round chat buttons are redrawn from scratch at 4x (`chat_button_art.py`) in the same colours and place; that adds about 55 MB of decoded texture memory across the whole game. The shticker book map is the restoration file at full
size (1024 px). The chat buttons (`phase_3_palette_4alla_1`, `gamegui_palette_2tlla_1`, with their alpha masks)
are GremzyGames's remaster, and nothing else is from his set. Where a restoration sheet is smaller than ours, has a
different layout or extra art, or does not exist, our texture is kept. Contributor additions are untouched.
Built by `build_restoration_pack.py`. The previous original-texture packs are commit `f269620`.

## 256 px textures (previous)

The packs in `main` are the 256 px set: every texture longer than 256 px on its longest side is scaled
down to 256 px (ratio kept, alpha companions `name_a.rgb` scaled with their picture). The shticker book map
and the Pick a Toon screen (sky backdrop, background, panel sheets) stay at full size. Made by
`downscale_textures.py` from the full-size packs (commit 07d4921, the 5x set), with everything else in each
pack copied unchanged and the same file lists. Any texture that was already over 256 px in the original packs
(commit d646d29) keeps the size it had there (the current texture scaled to the original's size, or the original file when the
current one is smaller): pass the original packs as the third argument. To get the full-size set back, check out the packs from 07d4921.
(An earlier 128 px set, commit a0d57b4, was too soft for the Pick a Toon screen.)


## Original textures (previous)

The packs are the original Open Toontown textures again, as they were in `d646d29`: every contributor addition stays (Darth's
Lawbot field offices, MissPickles' phase_4 update, MildMikeX's holiday cosmetics, the angel wings) and the shticker book map
(`phase_3.5/maps/toontown_map` and its alpha) stays at 1024 px. Nothing else is upscaled or downscaled.
The 256 px set is commit `3ae0b07`, the 128 px set `a0d57b4`, the 5x set `07d4921`; `downscale_textures.py` still rebuilds those.
