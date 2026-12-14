"""Build the Toontown Texture Restoration set at Open Toontown's texture sizes.

Starts from the packs in main (Open Toontown's textures plus the contributor additions), then:

  * every texture that is still exactly Open Toontown's own file is replaced by the matching
    picture from the Toontown Texture Restoration project (master, jpg/), scaled DOWN to the size
    Open Toontown's file has, so nothing gets bigger in memory;
  * textures that the chat buttons and every tree model draw with are kept at twice Open Toontown's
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

    python build_restoration_pack.py <restoration jpg folder> <output folder>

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

import chat_button_art

OT_REV = "8d88e9c"      # the first commit: Open Toontown's own resources
GREMZY_REV = "f94fb65"  # holds Gremzy's remastered chat button sheets
BASE_REV = "f269620"  # main before the restoration set (Open Toontown plus the contributor additions)
SHARP_SCALE = 2
SHARP_CAP = 512
# a sheet the restoration has no bigger version of; it is enlarged with a smooth filter, and the three round chat buttons on it
# are drawn again from scratch at that size (chat_button_art.py), because a phone draws them about 130 px wide
ENLARGE = {"gamegui_palette_4alla_3.jpg": 4}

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


def decoded_mb(size):
    return size[0] * size[1] * 4 * 4 / 3 / 1e6


def main(src_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    packs = sorted(f for f in os.listdir(".") if f.endswith(".zip"))
    stats = Counter()
    skipped = Counter()
    notes = []
    mem_before = mem_after = 0.0
    sizes_ok = True
    sharp = sharp_textures()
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
                skipped["edited by a contributor"] += 1
                continue
            sp = os.path.join(src_dir, n)
            if not os.path.exists(sp):
                skipped["no restoration file"] += 1
                continue
            try:
                o_img = Image.open(io.BytesIO(ot.read(n))).convert("RGB")
                s_img = Image.open(sp).convert("RGB")
            except Exception:
                skipped["unreadable"] += 1
                continue
            osz, ssz = o_img.size, s_img.size
            if ssz[0] < osz[0] or ssz[1] < osz[1]:
                skipped["restoration is smaller, kept ours"] += 1
                continue
            # the restoration sometimes redraws a sheet with other proportions but the same picture (the tree top is
            # 128x128 here and 256x512 there); for the chat button and tree textures that is squeezed to our shape,
            # and the same comparisons below still have to pass
            if (abs(ssz[0] / ssz[1] - osz[0] / osz[1]) > RATIO_TOL * osz[0] / osz[1]
                    and os.path.basename(n).lower() not in sharp):
                skipped["different proportions"] += 1
                continue
            an = n[:-4] + "_a.rgb"
            has_a = an in names and an in ot_names
            s_alpha = None
            o_cmp = o_img
            s_small = s_img.resize(osz, Image.LANCZOS)
            s_cmp = s_small
            tsz = osz
            enlarge = ENLARGE.get(os.path.basename(n).lower(), 0)
            if enlarge:
                tsz = (osz[0] * enlarge, osz[1] * enlarge)
            elif os.path.basename(n).lower() in sharp:
                fx = min(SHARP_SCALE, SHARP_CAP / osz[0], ssz[0] / osz[0])
                fy = min(SHARP_SCALE, SHARP_CAP / osz[1], ssz[1] / osz[1])
                if fx > 1 or fy > 1:
                    tsz = (round(osz[0] * max(fx, 1)), round(osz[1] * max(fy, 1)))
            if has_a:
                ap = os.path.join(src_dir, an)
                if not os.path.exists(ap):
                    skipped["alpha mask missing in restoration"] += 1
                    continue
                try:
                    s_alpha = Image.open(ap).convert("L")
                    o_alpha = Image.open(io.BytesIO(ot.read(an))).convert("L")
                except Exception:
                    skipped["alpha unreadable"] += 1
                    continue
                if s_alpha.size != ssz or o_alpha.size != osz:
                    skipped["alpha size differs"] += 1
                    continue
                grey = Image.new("RGB", osz, (128, 128, 128))
                o_cmp = Image.composite(o_img, grey, o_alpha)
                s_cmp = Image.composite(s_small, grey, s_alpha.resize(osz, Image.LANCZOS))
            diff = ImageChops.difference(o_cmp, s_cmp)
            mad = sum(ImageStat.Stat(diff).mean) / 3
            bw, bh = max(1, osz[0] // 16), max(1, osz[1] // 16)
            blk = max(diff.convert("L").resize((bw, bh), Image.BOX).getdata())
            if mad > MAD_MAX:
                skipped["layout differs"] += 1
                continue
            if blk > BLOCK_MAX:
                skipped["a tile differs (extra art)"] += 1
                continue
            out_img = s_img.resize(tsz, Image.LANCZOS) if tsz != ssz else s_img
            out_alpha = (s_alpha.resize(tsz, Image.LANCZOS) if tsz != ssz else s_alpha) if has_a else None
            if enlarge and has_a:
                out_img, out_alpha = chat_button_art.redraw(out_img, out_alpha)
            plan[n] = jpg_bytes(out_img)
            if has_a:
                plan[an] = rgb_bytes(out_alpha)
            if tsz != osz:
                sharp_done.add(n)
                stats["chat button / tree pictures kept at twice our size"] += 1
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
            if i.filename in plan and i.filename not in BOOK_MAP and i.filename not in CHAT and i.filename not in sharp_done and a_sz != b_sz:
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
    json.dump({"stats": stats, "skipped": skipped}, open(os.path.join(out_dir, "build_report.json"), "w"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
