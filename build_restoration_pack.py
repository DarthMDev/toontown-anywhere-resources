"""Build the Toontown Texture Restoration set at Open Toontown's texture sizes.

Starts from the packs in main (Open Toontown's textures plus the contributor additions), then:

  * every texture that is still exactly Open Toontown's own file is replaced by the matching
    picture from the Toontown Texture Restoration project (master, jpg/), scaled DOWN to the size
    Open Toontown's file has, so nothing gets bigger in memory;
  * textures that toons (heads, bodies, clothes), the menus and HUD (models/gui), the chat buttons and every tree model draw with are kept at twice Open Toontown's
    size (never over 512 px on the long side) instead, because at Open Toontown's size they look soft
    on a phone;
  * the shticker book map (toontown_map + alpha) is the restoration file at full size;
  * the chat buttons (phase_3_palette_4alla_1 and gamegui_palette_2tlla_1, with their alpha masks)
    come from Gremzy's remaster, and nothing else does;
  * everything else (contributor additions, models, sounds, DNA) is copied unchanged.

A restoration picture is only used where it lines up with ours: it is shrunk to our size and
compared with our picture (alpha included) and with every 1/16th tile of it, so a sheet with a
different layout, or a tile that carries extra art such as classic characters, keeps our texture.
A source that is smaller than ours is never scaled up; ours is kept.

    python build_restoration_pack.py <restoration jpg folder> <output folder> [<zip with the round chat buttons>]

Run it from the repository folder. Packs are written ZIP_STORED with the same file lists, order and
file dates as main.
"""
import hashlib
import io
import json
import os
import re
import zlib
import subprocess
import sys
import zipfile
from collections import Counter

from PIL import Image, ImageChops, ImageStat

OT_REV = "8d88e9c"      # the first commit: Open Toontown's own resources
GREMZY_REV = "f94fb65"  # holds Gremzy's remastered chat button sheets
BASE_REV = "f269620"  # main before the restoration set (Open Toontown plus the contributor additions)
SHARP_SCALE = 2          # most chat button / tree pictures are kept at twice our size ...
SHARP_SMALL_SCALE = 4    # ... the small ones (128 px or less on the long side) at four times
SHARP_CAP = 512
HOOD_CAP = 1024          # pictures only one neighbourhood draws with may go up to this, others to SHARP_CAP
HOOD_WORDS = ("safezone", "streets_palette", "melody_land", "daisys_garden", "dreamland", "donalds_dock", "burrrgh")

MAD_MAX = 14.0
BLOCK_MAX = 40.0
RATIO_TOL = 0.02

BOOK_MAP = {"phase_3.5/maps/toontown_map.jpg", "phase_3.5/maps/toontown_map_a.rgb"}
CHAT = {
    "phase_3/maps/phase_3_palette_4alla_1.jpg",
    "phase_3/maps/phase_3_palette_4alla_1_a.rgb",
    "phase_3.5/maps/gamegui_palette_2tlla_1.jpg",
    "phase_3.5/maps/gamegui_palette_2tlla_1_a.rgb",
}


# the three round chat buttons (and their alpha mask) come from this zip when it is given as the third argument
CHAT_ZIP_PREFIX = "Resources-Upscaled-4x/"
CHAT_ZIP_FILES = {
    "phase_3.5/maps/gamegui_palette_4alla_3.jpg",
    "phase_3.5/maps/gamegui_palette_4alla_3_a.rgb",
}


def git_zip(rev, name):
    blob = subprocess.run(["git", "show", rev + ":" + name], capture_output=True, check=True).stdout
    return zipfile.ZipFile(io.BytesIO(blob))


def jpg_bytes(im):
    b = io.BytesIO()
    im.convert("RGB").save(b, "JPEG", quality=92, subsampling=0, optimize=True)
    return b.getvalue()


def rgb_bytes(im):
    b = io.BytesIO()
    im.convert("L").save(b, "SGI")
    return b.getvalue()


def sharp_textures():
    """Names (lower case, no folder) of the pictures that the chat buttons and the tree models draw with."""
    names = set()
    for pack in sorted(f for f in os.listdir(".") if f.endswith(".zip")):
        z = git_zip(BASE_REV, pack)
        for n in z.namelist():
            low = n.lower()
            wanted = low.endswith("models/gui/chat_input_gui.bam.pz") or (
                low.endswith(".bam.pz") and "tree" in os.path.basename(low) and "treehouse" not in low)
            if not wanted:
                continue
            try:
                data = zlib.decompress(z.read(n))
            except Exception:
                continue
            for m in re.findall(rb"[\w./-]*\.jpg", data):
                names.add(os.path.basename(m.decode()).lower())
    return names

TOON_MODEL = re.compile(r"^(tt_a_chr|avatar-|(bear|cat|duck|horse|monkey|mouse|pig|rabbit)-heads|dog(LL|MM|SS)_|dog-lashes)")


def toon_and_hud_textures():
    """Names (lower case) of the pictures that toons (heads, bodies, clothes) and the menus and HUD (models/gui) draw with."""
    names = set()
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "toon_clothing_textures.txt"), encoding="utf8") as f:
        names.update(line.strip().lower() for line in f if line.strip())
    for pack in sorted(f for f in os.listdir(".") if f.endswith(".zip")):
        z = git_zip(BASE_REV, pack)
        for n in z.namelist():
            low = n.lower()
            base = os.path.basename(low)
            if not low.endswith(".bam.pz"):
                continue
            toon = "/models/char/" in low and (TOON_MODEL.match(base) or base.endswith(("-clothes.bam.pz", "-clothes2.bam.pz", "-shirts.bam.pz")))
            if not (toon or "/models/gui/" in low):
                continue
            try:
                data = zlib.decompress(z.read(n))
            except Exception:
                continue
            for m in re.findall(rb"[\w./-]*\.jpg", data):
                names.add(os.path.basename(m.decode()).lower())
    return names


def decoded_mb(size):
    return size[0] * size[1] * 4 * 4 / 3 / 1e6


def main(src_dir, out_dir, chat_zip=None):
    chat_zf = zipfile.ZipFile(chat_zip) if chat_zip else None
    os.makedirs(out_dir, exist_ok=True)
    packs = sorted(f for f in os.listdir(".") if f.endswith(".zip"))
    stats = Counter()
    skipped = Counter()
    sharp_skips = []
    notes = []
    mem_before = mem_after = 0.0
    sizes_ok = True
    sharp = sharp_textures() | toon_and_hud_textures()
    sharp_done = set()

    for pack in packs:
        base = git_zip(BASE_REV, pack)
        ot = git_zip(OT_REV, pack)
        gz = git_zip(GREMZY_REV, pack)
        names = set(base.namelist())
        ot_names = set(ot.namelist())
        plan = {}

        for n in base.namelist():
            if n in CHAT:
                plan[n] = gz.read(n)
                stats["chat button files from Gremzy"] += 1
                continue
            if chat_zf is not None and n in CHAT_ZIP_FILES:
                plan[n] = chat_zf.read(CHAT_ZIP_PREFIX + n)
                stats["round chat button files from the downloads zip"] += 1
                continue
            if n in BOOK_MAP:
                sp = os.path.join(src_dir, n)
                if os.path.exists(sp):
                    plan[n] = open(sp, "rb").read()
                    stats["book map files at full size"] += 1
                continue
            if not n.lower().endswith(".jpg") or n not in ot_names:
                continue
            # contributor edits to an Open Toontown file are theirs, never overwritten
            if hashlib.md5(base.read(n)).digest() != hashlib.md5(ot.read(n)).digest():
                skipped["edited by a contributor"] += 1; sharp_skips.append((n, "edited by a contributor"))
                continue
            sp = os.path.join(src_dir, n)
            if not os.path.exists(sp):
                skipped["no restoration file"] += 1; sharp_skips.append((n, "no restoration file"))
                continue
            try:
                o_img = Image.open(io.BytesIO(ot.read(n))).convert("RGB")
                s_img = Image.open(sp).convert("RGB")
            except Exception:
                skipped["unreadable"] += 1; sharp_skips.append((n, "unreadable"))
                continue
            osz, ssz = o_img.size, s_img.size
            if ssz[0] < osz[0] or ssz[1] < osz[1]:
                skipped["restoration is smaller, kept ours"] += 1; sharp_skips.append((n, "restoration is smaller, kept ours"))
                continue
            # the restoration sometimes redraws a sheet with other proportions but the same picture (the tree top is
            # 128x128 here and 256x512 there); for the chat button and tree textures that is squeezed to our shape,
            # and the same comparisons below still have to pass
            if (abs(ssz[0] / ssz[1] - osz[0] / osz[1]) > RATIO_TOL * osz[0] / osz[1]
                    and os.path.basename(n).lower() not in sharp):
                skipped["different proportions"] += 1; sharp_skips.append((n, "different proportions"))
                continue
            an = n[:-4] + "_a.rgb"
            has_a = an in names and an in ot_names
            s_alpha = None
            o_cmp = o_img
            s_small = s_img.resize(osz, Image.LANCZOS)
            s_cmp = s_small
            tsz = osz
            if os.path.basename(n).lower() in sharp:
                bn = os.path.basename(n).lower()
                cap = HOOD_CAP if any(w in bn for w in HOOD_WORDS) else SHARP_CAP
                scale = SHARP_SMALL_SCALE if max(osz) <= 128 else SHARP_SCALE
                if cap == HOOD_CAP:
                    scale = max(scale, 4)
                fx = min(scale, cap / osz[0], ssz[0] / osz[0])
                fy = min(scale, cap / osz[1], ssz[1] / osz[1])
                if fx > 1 or fy > 1:
                    tsz = (round(osz[0] * max(fx, 1)), round(osz[1] * max(fy, 1)))
            if has_a:
                ap = os.path.join(src_dir, an)
                if not os.path.exists(ap):
                    skipped["alpha mask missing in restoration"] += 1; sharp_skips.append((n, "alpha mask missing in restoration"))
                    continue
                try:
                    s_alpha = Image.open(ap).convert("L")
                    o_alpha = Image.open(io.BytesIO(ot.read(an))).convert("L")
                except Exception:
                    skipped["alpha unreadable"] += 1; sharp_skips.append((n, "alpha unreadable"))
                    continue
                if s_alpha.size != ssz or o_alpha.size != osz:
                    skipped["alpha size differs"] += 1; sharp_skips.append((n, "alpha size differs"))
                    continue
                grey = Image.new("RGB", osz, (128, 128, 128))
                o_cmp = Image.composite(o_img, grey, o_alpha)
                s_cmp = Image.composite(s_small, grey, s_alpha.resize(osz, Image.LANCZOS))
            diff = ImageChops.difference(o_cmp, s_cmp)
            mad = sum(ImageStat.Stat(diff).mean) / 3
            bw, bh = max(1, osz[0] // 16), max(1, osz[1] // 16)
            blk = max(diff.convert("L").resize((bw, bh), Image.BOX).getdata())
            # a tree the restoration has redrawn (other colours and leaves) still fits our model when its outline, the alpha
            # mask, lines up; the colour comparison is then skipped for it
            tree_redrawn = False
            if (mad > MAD_MAX or blk > BLOCK_MAX) and has_a and os.path.basename(n).lower() in sharp and "tree" in os.path.basename(n).lower():
                a_diff = ImageChops.difference(o_alpha, s_alpha.resize(osz, Image.LANCZOS))
                tree_redrawn = ImageStat.Stat(a_diff).mean[0] <= MAD_MAX
            if mad > MAD_MAX and not tree_redrawn:
                skipped["layout differs"] += 1; sharp_skips.append((n, "layout differs"))
                continue
            if blk > BLOCK_MAX and not tree_redrawn:
                skipped["a tile differs (extra art)"] += 1; sharp_skips.append((n, "a tile differs (extra art)"))
                continue
            out_img = s_img.resize(tsz, Image.LANCZOS) if tsz != ssz else s_img
            out_alpha = (s_alpha.resize(tsz, Image.LANCZOS) if tsz != ssz else s_alpha) if has_a else None
            plan[n] = jpg_bytes(out_img)
            if has_a:
                plan[an] = rgb_bytes(out_alpha)
            if tsz != osz:
                sharp_done.add(n)
                stats["chat button / tree pictures kept larger than our size"] += 1
            else:
                stats["pictures from restoration, at our size"] += 1
                if ssz != osz:
                    stats["  of which scaled down"] += 1

        out = os.path.join(out_dir, pack)
        with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
            for i in base.infolist():
                data = plan.get(i.filename)
                if data is None:
                    data = base.read(i)
                zi = zipfile.ZipInfo(i.filename, i.date_time)
                zi.compress_type = zipfile.ZIP_STORED
                zi.external_attr = i.external_attr
                z.writestr(zi, data)
        chk = zipfile.ZipFile(out)
        assert chk.testzip() is None and chk.namelist() == base.namelist(), pack
        assert all(i.compress_type == 0 and not i.flag_bits & 8 for i in chk.infolist()), pack

        # memory and size check
        for i in base.infolist():
            if not i.filename.lower().endswith((".jpg", ".png")):
                continue
            try:
                b_sz = Image.open(io.BytesIO(base.read(i.filename))).size
                a_sz = Image.open(io.BytesIO(chk.read(i.filename))).size
            except Exception:
                continue
            mem_before += decoded_mb(b_sz)
            mem_after += decoded_mb(a_sz)
            if i.filename in plan and i.filename not in BOOK_MAP and i.filename not in CHAT and i.filename not in CHAT_ZIP_FILES and i.filename not in sharp_done and a_sz != b_sz:
                sizes_ok = False
                notes.append("SIZE MISMATCH " + i.filename)
        print("wrote", pack, round(os.path.getsize(out) / 1e6, 1), "MB", "(%d files replaced)" % len(plan))

    print()
    for k, v in sorted(stats.items()):
        print("%-48s %d" % (k, v))
    print("kept ours, by reason:")
    for k, v in skipped.most_common():
        print("  %-46s %d" % (k, v))
    print("decoded texture memory (RGBA + mips): main %.0f MB -> new %.0f MB" % (mem_before, mem_after))
    print("every swapped picture is at Open Toontown's size, apart from the chat button / tree ones:", sizes_ok)
    for m in notes:
        print(m)
    for sn, why in sharp_skips:
        if os.path.basename(sn).lower() in sharp:
            print("  tree/chat texture kept at our size: %-70s %s" % (sn, why))
    json.dump({"stats": stats, "skipped": skipped}, open(os.path.join(out_dir, "build_report.json"), "w"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
