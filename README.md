# toontown-anywhere-resources

Game resource packs (textures, models, sounds) served by Toontown: Anywhere. Private repo.
Each `phase_*.zip` is one pack; `models.zip` holds shared models.

## Texture credits

The textures in these packs come from the leaked original game art, rebuilt at higher resolution by community projects:

- **Project: Bikehorn** by Joey (toonjoey/toontown-project-bikehorn, `toontown-online` branch): original-resolution textures with hand fixes (Cashbot HQ box, Toon Hall portraits, curb seams, transparency repairs and more). No licence is published; the author asks that the work be credited and not passed off as someone else's.
- **Toontown Texture Restoration**: the source textures used for most of the other upgrades.

Our own additions (holiday cosmetics, the Lawbot Field Office, the redrawn Fish Album scroll triangles and chat chevrons) are kept as they were.

## 128 px textures (live)

The packs in `main` are the 128 px set: every texture longer than 128 px on its longest side is scaled
down to 128 px (ratio kept, alpha companions `name_a.rgb` scaled with their picture). The shticker book map
(`toontown_map` and its alpha) stays at full size. Made by `downscale_textures.py` from the previous full-size
packs (commit 07d4921, the 5x set), with everything else in each pack copied unchanged and the same file lists.
To get the full-size set back, check out the packs from 07d4921.
