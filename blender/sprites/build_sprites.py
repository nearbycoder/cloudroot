"""Build Cloudroot 2D sprites.

    blender -b --factory-startup -P blender/sprites/build_sprites.py -- [names | categories | all] [sheet]

No args (or 'all') builds everything, the paper grain texture and the contact sheet. Names and
categories can be mixed; 'sheet' (re)builds blender/_build/sheet2d.png from the PNGs on disk;
'grain' (re)builds game/Assets/Art/Textures/paper_grain.png.
Categories: sprig, nodes, items, structures, tools, creatures, deco, env, sky, fx, ui,
islands, app.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import lib2d  # noqa: E402
import s_sprig  # noqa: E402,F401
import s_nodes  # noqa: E402,F401
import s_items  # noqa: E402,F401
import s_structures  # noqa: E402,F401
import s_tools  # noqa: E402,F401
import s_creatures  # noqa: E402,F401
import s_env  # noqa: E402,F401
import s_ui  # noqa: E402,F401


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    want_sheet = "sheet" in argv or not argv or "all" in argv
    want_grain = "grain" in argv or not argv or "all" in argv
    sel = [a for a in argv if a not in ("sheet", "all", "grain")]
    names = []
    if not sel and (not argv or "all" in argv):
        names = list(lib2d.ORDER)
    else:
        cats = {lib2d.SPRITES[n]["cat"] for n in lib2d.ORDER}
        for a in sel:
            if a in lib2d.SPRITES:
                names.append(a)
            elif a in cats:
                names.extend(n for n in lib2d.ORDER if lib2d.SPRITES[n]["cat"] == a)
            else:
                print("!! unknown sprite or category:", a)
    # keep registry order, de-dupe, pull in group mates
    picked = set(names)
    for n in list(picked):
        g = lib2d.SPRITES[n]["group"]
        if g:
            picked.update(m for m in lib2d.ORDER if lib2d.SPRITES[m]["group"] == g)
    names = [n for n in lib2d.ORDER if n in picked]

    manifest = lib2d.load_manifest()
    t_all = time.time()
    done = set()
    for n in names:
        if n in done:
            continue
        spec = lib2d.SPRITES[n]
        group = [m for m in names if spec["group"] and lib2d.SPRITES[m]["group"] == spec["group"]] or [n]
        t = time.time()
        results = [lib2d.render_sprite(lib2d.SPRITES[m]) for m in group]
        written = lib2d.finalize(results, manifest)
        lib2d.save_manifest(manifest)   # incremental: the engine integrates as we go
        for w in written:
            e = manifest["sprites"].get(w)
            print("SPRITE %-24s %s  %.1fs" % (w, "%dx%d pivot=%s" % (e["w"], e["h"], e["pivot"]) if e else "(app icon)",
                                              time.time() - t))
        done.update(group)
    print("BUILT %d sprites in %.1fs" % (len(done), time.time() - t_all))
    if want_grain:
        import paper_grain
        paper_grain.build()
    if want_sheet:
        import sheet
        sheet.build()
    # intermediate EXR passes are scratch only
    if os.path.isdir(lib2d.BUILD_DIR):
        for f in os.listdir(lib2d.BUILD_DIR):
            if f.endswith(".exr"):
                os.remove(os.path.join(lib2d.BUILD_DIR, f))


main()
