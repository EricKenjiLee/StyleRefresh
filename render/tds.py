"""A small reader for Autodesk .3ds files, which this Blender build cannot import.

    meshes, materials = read_3ds(path)

meshes is a list of dicts: name, verts [(x, y, z)], faces [(a, b, c)], uvs [(u, v)] or [], groups {material name: [face index]}.
materials maps a material name to its diffuse colour as (r, g, b) in 0..1, or None.
Vertices are returned as stored, which in a .3ds file is already world space; the units are whatever the file used.
Only the editor chunks are read (objects, triangle meshes, materials). Cameras, lights and keyframes are skipped.
"""
import struct

MAIN, EDIT, OBJECT, TRIMESH = 0x4D4D, 0x3D3D, 0x4000, 0x4100
VERTS, FACES, FACE_MAT, UVS = 0x4110, 0x4120, 0x4130, 0x4140
MATERIAL, MAT_NAME, MAT_DIFFUSE, RGB_BYTE, RGB_FLOAT, RGB_BYTE_G, RGB_FLOAT_G = 0xAFFF, 0xA000, 0xA020, 0x0011, 0x0010, 0x0012, 0x0013


def _cstr(data, pos):
    end = data.index(b"\0", pos)
    return data[pos:end].decode("latin-1"), end + 1


def _chunks(data, pos, end):
    while pos + 6 <= end:
        cid, length = struct.unpack_from("<HI", data, pos)
        if length < 6 or pos + length > end:
            return
        yield cid, pos + 6, pos + length
        pos += length


def _colour(data, pos, end):
    for cid, a, b in _chunks(data, pos, end):
        if cid in (RGB_BYTE, RGB_BYTE_G):
            return tuple(v / 255 for v in struct.unpack_from("<3B", data, a))
        if cid in (RGB_FLOAT, RGB_FLOAT_G):
            return struct.unpack_from("<3f", data, a)
    return None


def _trimesh(data, pos, end, name):
    mesh = {"name": name, "verts": [], "faces": [], "uvs": [], "groups": {}}
    for cid, a, b in _chunks(data, pos, end):
        if cid == VERTS:
            n = struct.unpack_from("<H", data, a)[0]
            flat = struct.unpack_from("<%df" % (3 * n), data, a + 2)
            mesh["verts"] = [flat[i:i + 3] for i in range(0, 3 * n, 3)]
        elif cid == UVS:
            n = struct.unpack_from("<H", data, a)[0]
            flat = struct.unpack_from("<%df" % (2 * n), data, a + 2)
            mesh["uvs"] = [flat[i:i + 2] for i in range(0, 2 * n, 2)]
        elif cid == FACES:
            n = struct.unpack_from("<H", data, a)[0]
            flat = struct.unpack_from("<%dH" % (4 * n), data, a + 2)
            mesh["faces"] = [flat[i:i + 3] for i in range(0, 4 * n, 4)]
            for sub, sa, sb in _chunks(data, a + 2 + 8 * n, b):
                if sub == FACE_MAT:
                    mat, p = _cstr(data, sa)
                    k = struct.unpack_from("<H", data, p)[0]
                    mesh["groups"].setdefault(mat, []).extend(struct.unpack_from("<%dH" % k, data, p + 2))
    return mesh


def read_3ds(path):
    data = open(path, "rb").read()
    meshes, materials = [], {}
    cid, length = struct.unpack_from("<HI", data, 0)
    if cid != MAIN:
        raise ValueError("not a .3ds file: " + path)
    for cid, a, b in _chunks(data, 6, min(length, len(data))):
        if cid != EDIT:
            continue
        for sub, sa, sb in _chunks(data, a, b):
            if sub == OBJECT:
                name, p = _cstr(data, sa)
                for kind, ka, kb in _chunks(data, p, sb):
                    if kind == TRIMESH:
                        m = _trimesh(data, ka, kb, name)
                        if m["verts"] and m["faces"]:
                            meshes.append(m)
            elif sub == MATERIAL:
                name, colour = None, None
                for kind, ka, kb in _chunks(data, sa, sb):
                    if kind == MAT_NAME:
                        name, _ = _cstr(data, ka)
                    elif kind == MAT_DIFFUSE:
                        colour = _colour(data, ka, kb)
                if name is not None:
                    materials[name] = colour
    return meshes, materials


if __name__ == "__main__":
    import sys
    for f in sys.argv[1:]:
        ms, mats = read_3ds(f)
        xs = [v for m in ms for v in m["verts"]]
        lo = [min(v[i] for v in xs) for i in range(3)]
        hi = [max(v[i] for v in xs) for i in range(3)]
        print(f.split("/")[-1], len(ms), "meshes", sum(len(m["faces"]) for m in ms), "faces")
        print("  bbox", [round(v, 2) for v in lo], [round(v, 2) for v in hi], "size", [round(h - l, 2) for l, h in zip(lo, hi)])
        print("  materials", {k: (None if c is None else tuple(round(x, 2) for x in c)) for k, c in mats.items()})
        use = {}
        for m in ms:
            for k, fs in m["groups"].items():
                use[k] = use.get(k, 0) + len(fs)
        print("  faces by material", use)
