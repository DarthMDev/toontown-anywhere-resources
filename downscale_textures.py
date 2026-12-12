"""Make the 256 px texture packs.

Every texture (jpg / rgb / rgba / png) whose longest side is over 256 px is scaled down so the
longest side is 256 px (the other side keeps its ratio). Smaller textures are untouched. The shticker book map and the Pick a Toon
screen stay at full size (KEEP_FULL below). Alpha companions (name_a.rgb) follow the same rule as
their picture, so the pair keeps matching sizes. Everything else in a pack (models, sounds, DNA)
is copied as it is, in the same order, with the same compression.

    python downscale_textures.py <folder with the full-size packs> <output folder> [<folder with the original packs>]

With the third argument, any texture that was already over 256 px in the original packs keeps the
size it had there: the current texture is scaled to the original's size (the original file is used if
the current one is smaller), so nothing the original game shipped large is shrunk below that.

The output folder gets the same file names. Run it on the full-size packs; running it on its own
output changes nothing.
"""
import io
import os
import sys
import zipfile

from PIL import Image

MAX_SIDE = 256
EXTS = (".jpg", ".rgb", ".rgba", ".png")

# Textures that keep their full resolution: the shticker book map and the Pick a Toon screen
# (sky backdrop, background and panel sheets). Matched on the file name without folder,
# extension or "_a" alpha suffix, lower case.
KEEP_FULL = {
    "toontown_map",
    "pat_sky_backdrop",
    "tt_t_gui_pat_background",
    "pickatoon_palette_4amla_1",
    "pickatoon_palette_4amla_2",
    "av-chooser_fnlbg",
    "av-chooser_square_up",
    "background",
}


def keep_full(name):
    base = os.path.splitext(os.path.basename(name))[0].lower()
    if base.endswith("_a"):
        base = base[:-2]
    return base in KEEP_FULL


def shrink(name, data):
    """Returns new bytes for a texture, or None to keep the file as it is."""
    ext = os.path.splitext(name)[1].lower()
    if ext not in EXTS or keep_full(name):
        return None
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception:
        return None                                  # a format Pillow cannot read: leave it alone
    w, h = im.size
    m = max(w, h)
    if m <= MAX_SIDE:
        return None
    s = MAX_SIDE / float(m)
    size = (max(1, int(round(w * s))), max(1, int(round(h * s))))
    if im.mode == "P":
        im = im.convert("RGBA" if "transparency" in im.info else "RGB")
    out = im.resize(size, Image.LANCZOS)
    buf = io.BytesIO()
    if ext == ".jpg":
        out.convert("RGB").save(buf, "JPEG", quality=92, subsampling=0)
    elif ext == ".png":
        out.save(buf, "PNG", optimize=True)
    else:
        out.save(buf, "SGI")
    return buf.getvalue()


def original_big(orig, name, data):
    """For a texture that was over MAX_SIDE px in the original packs: the bytes to use. That is the
    current texture scaled to the original's size (so the newer art stays, at the size the
    original had), or the original file itself if the current one is smaller than the original.
    Returns None when the texture was not over MAX_SIDE in the original."""
    if orig is None or name not in orig.namelist() or os.path.splitext(name)[1].lower() not in EXTS:
        return None
    odata = orig.read(name)
    try:
        osize = Image.open(io.BytesIO(odata)).size
        if max(osize) <= MAX_SIDE:
            return None
        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception:
        return None
    if im.size == osize:
        return data
    if im.size[0] < osize[0] or im.size[1] < osize[1]:
        return odata
    ext = os.path.splitext(name)[1].lower()
    if im.mode == "P":
        im = im.convert("RGBA" if "transparency" in im.info else "RGB")
    out = im.resize(osize, Image.LANCZOS)
    buf = io.BytesIO()
    if ext == ".jpg":
        out.convert("RGB").save(buf, "JPEG", quality=92, subsampling=0)
    elif ext == ".png":
        out.save(buf, "PNG", optimize=True)
    else:
        out.save(buf, "SGI")
    return buf.getvalue()


def convert(src, dst, orig_path=None):
    changed = total = 0
    orig = zipfile.ZipFile(orig_path) if orig_path and os.path.exists(orig_path) else None
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            total += 1
            if not info.is_dir() and not keep_full(info.filename):
                back = original_big(orig, info.filename, data)
                new = back if back is not None else shrink(info.filename, data)
                if new is not None:
                    data = new
                    changed += 1
            zi = zipfile.ZipInfo(info.filename, info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zout.writestr(zi, data)
    return changed, total


if __name__ == "__main__":
    src_dir, dst_dir = sys.argv[1], sys.argv[2]
    orig_dir = sys.argv[3] if len(sys.argv) > 3 else None
    os.makedirs(dst_dir, exist_ok=True)
    for f in sorted(os.listdir(src_dir)):
        if f.endswith(".zip"):
            c, t = convert(os.path.join(src_dir, f), os.path.join(dst_dir, f),
                           os.path.join(orig_dir, f) if orig_dir else None)
            print("%-14s %5d of %5d files scaled  %6.1f -> %6.1f MB" % (
                f, c, t, os.path.getsize(os.path.join(src_dir, f)) / 1e6,
                os.path.getsize(os.path.join(dst_dir, f)) / 1e6))
