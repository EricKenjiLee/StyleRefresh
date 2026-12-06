"""Download the CC0 models, textures and photos that scene_real.py uses.

    python render/fetch_assets.py <asset dir> <art dir>

Everything comes from Poly Haven (polyhaven.com) and ShareTextures
(sharetextures.com), both CC0. Nothing downloaded here is committed.

<asset dir> receives the models and texture sets, plus the monstera leaf
textures that monstera_tex.py paints. <art dir> receives
ph1.jpg .. ph7.jpg and note0.jpg .. note7.jpg, landscape crops used as
stand-ins for personal photos, and the bedroom's public-domain art (two
Audubon plates and a Cajal drawing from Wikimedia Commons); add poster.jpg,
purkinje.jpg, chick.jpg and hippo.jpg to it yourself.
"""
import io
import json
import os
import sys
import time
import urllib.request
import zipfile

UA = "stylerefresh-render/1.0 (personal project)"
MODELS = {  # Poly Haven model id: texture resolution
    "modern_arm_chair_01": "2k", "potted_plant_02": "2k",  # the plant model supplies the terracotta pot
    "potted_plant_04": "1k", "vintage_microscope": "1k",
    "vintage_binocular": "1k", "decorative_book_set_01": "2k", "ceramic_vase_01": "1k", "ceramic_vase_02": "1k",
    "wooden_bowl_01": "1k",
    "alarm_clock_01": "1k", "wicker_basket_02": "1k", "anthurium_botany_01": "2k",   # bedroom
    "modern_ceiling_lamp_01": "1k", "pachira_aquatica_01": "1k", "ceramic_vase_04": "1k", "wooden_bowl_02": "1k",   # dining room
    "food_pears_asian_01": "1k", "lemon": "1k",
}
TEXTURES = ["laminate_floor_02", "walnut_veneer", "oak_veneer_01", "rough_linen", "velour_velvet", "knitted_fleece",
            "painted_plaster_wall", "brown_leather", "cotton_jersey"]
SOFA = "https://files.sharetextures.com/file/Share-Textures/3D_sofa_6"
# stand-in photo: (Poly Haven panorama, centre x, horizon y, width as a fraction of the panorama, aspect w/h)
PHOTOS = {
    "ph1": ("cape_hill", 0.72, 0.47, 0.13, 130 / 160), "ph2": ("umhlanga_sunrise", 0.50, 0.50, 0.16, 130 / 95),
    "ph3": ("cannon", 0.55, 0.50, 0.17, 130 / 95), "ph4": ("goegap", 0.42, 0.50, 0.14, 160 / 175),
    "ph5": ("kiara_1_dawn", 0.45, 0.50, 0.11, 100 / 120), "ph6": ("spiaggia_di_mondello", 0.55, 0.49, 0.11, 100 / 120),
    "ph7": ("golden_gate_hills", 0.55, 0.50, 0.24, 225 / 100),
}


# small prints for the bedroom's taped strip, cropped from the same panoramas
NOTES = [("cape_hill", 0.30, 0.50, 0.10, 1.5), ("umhlanga_sunrise", 0.20, 0.52, 0.09, 0.67), ("cannon", 0.15, 0.50, 0.12, 1.5),
         ("goegap", 0.80, 0.50, 0.10, 1.5), ("kiara_1_dawn", 0.80, 0.50, 0.08, 0.67), ("spiaggia_di_mondello", 0.20, 0.50, 0.10, 1.5),
         ("golden_gate_hills", 0.20, 0.50, 0.10, 1.5), ("golden_gate_hills", 0.85, 0.50, 0.08, 0.67)]
# bedroom art, public domain, from Wikimedia Commons. Draft 2 uses two Granville Redmond paintings
# (File:Granville_Redmond_-_California_poppy_field.jpg, 1915; File:Granville_Redmond_-_Afternoon_(Study).jpg, 1917).
# Draft 1 used File:425_Columbian_Humming_Bird.jpg,
# File:395_I._Audubon's_Warbler_-_2._Hermit_Warbler_-_3._Black-throated_gray_Warbler.jpg and File:SparrowTectum.jpg.
COMMONS = "https://upload.wikimedia.org/wikipedia/commons/"
ART = {
    "redmond_poppy.jpg": COMMONS + "thumb/d/dc/Granville_Redmond_-_California_poppy_field.jpg/"
                         "1280px-Granville_Redmond_-_California_poppy_field.jpg",
    "redmond_afternoon.jpg": COMMONS + "thumb/d/de/Granville_Redmond_-_Afternoon_%28Study%29.jpg/"
                             "1280px-Granville_Redmond_-_Afternoon_%28Study%29.jpg",
    "audubon425_sheet.jpg": COMMONS + "thumb/1/15/425_Columbian_Humming_Bird.jpg/1280px-425_Columbian_Humming_Bird.jpg",
    "audubon395_sheet.jpg": COMMONS + "thumb/a/a3/395_I._Audubon%27s_Warbler_-_2._Hermit_Warbler_-_3._Black-throated_gray_Warbler.jpg/"
                                "1280px-395_I._Audubon%27s_Warbler_-_2._Hermit_Warbler_-_3._Black-throated_gray_Warbler.jpg",
    "tectum_scan.jpg": COMMONS + "thumb/0/09/SparrowTectum.jpg/330px-SparrowTectum.jpg",   # the whole scan is 323 px wide
}


def get(url, dest=None):
    if dest and os.path.exists(dest):
        return None
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = r.read()
    if dest:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as f:
            f.write(data)
    return data


def files(asset_id):
    return json.loads(get("https://api.polyhaven.com/files/" + asset_id))


def main(root, art):
    root, art = os.path.abspath(root), os.path.abspath(art)
    for aid, res in MODELS.items():
        d = os.path.join(root, "ph_models", aid)
        entry = files(aid)["blend"][res]["blend"]
        get(entry["url"], os.path.join(d, os.path.basename(entry["url"])))
        for rel, inc in entry.get("include", {}).items():
            dest = os.path.normpath(os.path.join(d, rel))
            if dest.startswith(d + os.sep):
                get(inc["url"], dest)
        print("model", aid)
    for aid in TEXTURES:
        info = files(aid)
        for m in ("Diffuse", "nor_gl", "Rough"):
            get(info[m]["2k"]["jpg"]["url"], os.path.join(root, "ph_tex", aid, m + ".jpg"))
        print("texture", aid)
    d = os.path.join(root, "st", "sofa_6")
    get(SOFA + ".blend", os.path.join(d, "sofa_6.blend"))
    if not os.path.isdir(os.path.join(d, "3D_sofa_6-2K")):
        with zipfile.ZipFile(io.BytesIO(get(SOFA + "-2K.zip"))) as z:
            for name in z.namelist():
                dest = os.path.normpath(os.path.join(d, name))
                if dest.startswith(d + os.sep) and not name.endswith("/"):
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    with open(dest, "wb") as f:
                        f.write(z.read(name))
    print("sofa")
    from PIL import Image, ImageChops
    Image.MAX_IMAGE_PIXELS = None
    os.makedirs(art, exist_ok=True)
    crops = list(PHOTOS.items()) + [("note%d" % i, spec) for i, spec in enumerate(NOTES)]
    for name, (pano, cx, cy, fw, aspect) in crops:
        src = os.path.join(root, "pano", pano + ".jpg")
        if not os.path.exists(src):
            get(files(pano)["tonemapped"]["url"], src)
        im = Image.open(src).convert("RGB")
        W, H = im.size
        w = int(W * fw)
        h = int(w / aspect)
        x0, y0 = int(W * cx - w / 2), int(H * cy - h * 0.55)
        crop = im.crop((x0, y0, x0 + w, y0 + h))
        crop.thumbnail((1000, 1000))
        crop.save(os.path.join(art, name + ".jpg"), quality=90)
    print("photos")
    for name, url in ART.items():
        if not os.path.exists(os.path.join(art, name)):
            get(url, os.path.join(art, name))
            time.sleep(10)                      # Wikimedia asks automated clients to go slowly
    # the two landscapes hang as a pair of 20 x 16 in prints: crop both to 5:4 (cx = centre of the crop across the width)
    for src, name, cx in (("redmond_poppy", "land1", 0.60), ("redmond_afternoon", "land2", 0.5)):
        im = Image.open(os.path.join(art, src + ".jpg")).convert("RGB")
        w = min(im.width, int(im.height * 1.25))
        h = int(w / 1.25)
        x0 = min(max(int(im.width * cx - w / 2), 0), im.width - w)
        y0 = (im.height - h) // 2
        im.crop((x0, y0, x0 + w, y0 + h)).save(os.path.join(art, name + ".jpg"), quality=92)
    # the sparrow drawing is a small scan: set it on a sheet of cream paper so it fills its frame like a print
    # the Audubon scans show the whole sheet: keep the printed plate in the middle
    for name, (x0, y0, x1, y1) in {"audubon425": (0.275, 0.25, 0.755, 0.745), "audubon395": (0.245, 0.245, 0.725, 0.74)}.items():
        im = Image.open(os.path.join(art, name + "_sheet.jpg")).convert("RGB")
        im.crop((int(im.width * x0), int(im.height * y0), int(im.width * x1), int(im.height * y1))).save(os.path.join(art, name + ".jpg"), quality=92)
    scan = Image.open(os.path.join(art, "tectum_scan.jpg")).convert("RGB")
    sheet = Image.new("RGB", (900, 1400), (240, 233, 216))
    w = 760
    scan = scan.resize((w, int(scan.height * w / scan.width)), Image.LANCZOS)
    scan = ImageChops.multiply(scan, Image.new("RGB", scan.size, (240, 233, 216)))   # white paper becomes the sheet colour
    sheet.paste(scan, ((900 - w) // 2, (1400 - scan.height) // 2 - 40))
    sheet.save(os.path.join(art, "tectum.jpg"), quality=92)
    print("bedroom art")
    if not os.path.isdir(os.path.join(root, "monstera")):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import monstera_tex
        monstera_tex.main(root)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
