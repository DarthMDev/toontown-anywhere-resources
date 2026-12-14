# toontown-anywhere-resources

Game resource packs (textures, models, sounds) served by Toontown: Anywhere. Private repo.
Each `phase_*.zip` is one pack; `models.zip` holds shared models.

## What is in `main`

The textures are the Toontown Texture Restoration set, scaled down to the size Open Toontown's own file has
(about 1,470 textures), plus the following. Everything else is Open Toontown's original, unchanged.

- **Kept bigger than Open Toontown's:** the pictures that toons (heads, bodies, clothes), the menus and HUD
  (`models/gui`) and every tree model draw with. Four times the size when 128 px or less on the long side,
  otherwise twice (up to 512 px, or 1024 px for sheets only one neighbourhood uses), never past what the
  restoration has. That adds about 350 MB of decoded texture memory across the whole game; a scene loads only part of it.
- **Full size:** the shticker book map (`phase_3.5/maps/toontown_map` and its alpha).
- **Chat buttons:** the sheet with the three round buttons, `gamegui_palette_4alla_3` (512 px, with its alpha mask),
  comes from the `Resources-Upscaled-4x` zip, because the restoration has no bigger version of it.
- **Our own work, never overwritten:** the holiday cosmetics, the Lawbot Field Offices, the redrawn Fish Album
  scroll triangles and chat chevrons, and every other contributor addition.

Built by `build_restoration_pack.py`:

```
python -I build_restoration_pack.py <restoration jpg folder> <output folder> [<upscaled-4x zip>]
```

## Credits

- **Toontown Texture Restoration**: the source of the upgraded textures.
- **Gremzy**: the remastered chat sheets.
- Contributors: Darth (Lawbot Field Offices), MissPickles (phase_4 update), MildMikeX (holiday cosmetics and Holly Jolly Games assets).

## Earlier sets

Each is a commit; check out its packs to get it back. `downscale_textures.py` rebuilds the 256 px and 128 px sets.

| Set | Commit |
|---|---|
| Original Open Toontown textures (plus contributor additions, book map at 1024 px) | `f269620` |
| 256 px set | `3ae0b07` |
| 128 px set (too soft for the Pick a Toon screen) | `a0d57b4` |
| 5x full-size set | `07d4921` |
