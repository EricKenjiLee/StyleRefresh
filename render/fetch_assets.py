"""Download the CC0 models, textures and photos that scene_real.py uses.

    python render/fetch_assets.py <asset dir> <art dir>

Everything comes from Poly Haven (polyhaven.com) and ShareTextures
(sharetextures.com), both CC0. Nothing downloaded here is committed.

<asset dir> receives the models and texture sets, plus the monstera leaf
textures that monstera_tex.py paints. <art dir> receives
ph1.jpg .. ph7.jpg, landscape crops used as stand-ins for personal photos;
add poster.jpg, purkinje.jpg, chick.jpg and hippo.jpg to it yourself.
"""
import io
import json
import os
import sys
import urllib.request
import zipfile

UA = "stylerefresh-render/1.0 (personal project)"
MODELS = {  # Poly Haven model id: texture resolution
    "modern_arm_chair_01": "2k", "potted_plant_02": "2k",  # the plant model supplies the terracotta pot
    "potted_plant_04": "1k", "vintage_microscope": "1k",
    "vintage_binocular": "1k", "decorative_book_set_01": "2k", "ceramic_vase_01": "1k", "ceramic_vase_02": "1k",
    "wooden_bowl_01": "1k",
}
TEXTURES = ["laminate_floor_02", "walnut_veneer", "oak_veneer_01", "rough_linen", "velour_velvet", "knitted_fleece",
            "painted_plaster_wall"]
SOFA = "https://files.sharetextures.com/file/Share-Textures/3D_sofa_6"
# stand-in photo: (Poly Haven panorama, centre x, horizon y, width as a fraction of the panorama, aspect w/h)
PHOTOS = {
    "ph1": ("cape_hill", 0.72, 0.47, 0.13, 130 / 160), "ph2": ("umhlanga_sunrise", 0.50, 0.50, 0.16, 130 / 95),
    "ph3": ("cannon", 0.55, 0.50, 0.17, 130 / 95), "ph4": ("goegap", 0.42, 0.50, 0.14, 160 / 175),
    "ph5": ("kiara_1_dawn", 0.45, 0.50, 0.11, 100 / 120), "ph6": ("spiaggia_di_mondello", 0.55, 0.49, 0.11, 100 / 120),
    "ph7": ("golden_gate_hills", 0.55, 0.50, 0.24, 225 / 100),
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
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    os.makedirs(art, exist_ok=True)
    for name, (pano, cx, cy, fw, aspect) in PHOTOS.items():
        src = os.path.join(root, "pano", pano + ".jpg")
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
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import monstera_tex
    monstera_tex.main(root)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
