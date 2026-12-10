"""Cloudroot shared palette — the single colour source for every 2D sprite.

The sprite builder (blender/sprites/lib2d.py) reads PALETTE by key, so recolouring a key here
recolours every sprite that uses it on the next build.

Entry format: key: (hex_color, emission, smoothness, metallic). Only the hex colour is used by the
2D pipeline; ``emit_`` keys mark colours that read as glowing light sources.
"""
import json
import os

PALETTE = {
    # --- ground / terrain -------------------------------------------------------------
    "grass":          ("#7BC74D", 0.0, 0.15, 0.0),
    "grass_alt":      ("#71BE46", 0.0, 0.15, 0.0),   # subtle checker tone for island tops
    "grass_dark":     ("#5AA83C", 0.0, 0.15, 0.0),
    "path":           ("#D9B98A", 0.0, 0.10, 0.0),
    "soil":           ("#9B6B43", 0.0, 0.10, 0.0),
    "soil_dark":      ("#6E4A2F", 0.0, 0.10, 0.0),
    "rock":           ("#8D8F9A", 0.0, 0.20, 0.0),
    "rock_dark":      ("#6B6D78", 0.0, 0.20, 0.0),
    "rock_light":     ("#A9ABB5", 0.0, 0.20, 0.0),
    "stone":          ("#BDB5AA", 0.0, 0.20, 0.0),   # warm masonry stone for structures
    "stone_dark":     ("#948B80", 0.0, 0.20, 0.0),
    # --- meadow -----------------------------------------------------------------------
    "bark":           ("#7A5134", 0.0, 0.10, 0.0),
    "bark_dark":      ("#5C3B25", 0.0, 0.10, 0.0),
    "leaf":           ("#5DBB4C", 0.0, 0.20, 0.0),
    "leaf_light":     ("#8EDB5A", 0.0, 0.20, 0.0),
    "leaf_dark":      ("#46A044", 0.0, 0.20, 0.0),
    "berry":          ("#E5455B", 0.0, 0.55, 0.0),
    "petal_pink":     ("#FF8FB1", 0.0, 0.25, 0.0),
    "petal_yellow":   ("#FFD447", 0.0, 0.25, 0.0),
    "petal_white":    ("#FFF8EE", 0.0, 0.25, 0.0),
    # --- frost ------------------------------------------------------------------------
    "snow":           ("#F3F7FF", 0.0, 0.25, 0.0),
    "snow_alt":       ("#DCE7F7", 0.0, 0.25, 0.0),
    "snow_shade":     ("#CFDCF0", 0.0, 0.25, 0.0),
    "path_frost":     ("#B9CBE0", 0.0, 0.30, 0.0),
    "ice":            ("#A8E3FF", 0.0, 0.85, 0.0),
    "emit_frost":     ("#9FE8FF", 0.9, 0.85, 0.0),
    "frost_rock":     ("#9DB3C9", 0.0, 0.25, 0.0),
    "frost_rock_dark": ("#7A90A8", 0.0, 0.25, 0.0),
    "pine":           ("#2F8C6E", 0.0, 0.15, 0.0),
    "pine_light":     ("#3FA97F", 0.0, 0.15, 0.0),
    # --- dunes ------------------------------------------------------------------------
    "sand":           ("#F2D28B", 0.0, 0.10, 0.0),
    "sand_alt":       ("#ECC981", 0.0, 0.10, 0.0),
    "sand_dark":      ("#DDB46A", 0.0, 0.10, 0.0),
    "sandstone":      ("#E0A458", 0.0, 0.15, 0.0),
    "sandstone_dark": ("#C7843F", 0.0, 0.15, 0.0),
    "cactus":         ("#57A863", 0.0, 0.20, 0.0),
    "cactus_light":   ("#77C47A", 0.0, 0.20, 0.0),
    "sunfruit":       ("#FF9F1C", 0.0, 0.45, 0.0),
    "dry_grass":      ("#D7B766", 0.0, 0.10, 0.0),
    # --- mire -------------------------------------------------------------------------
    "moss":           ("#3FA38A", 0.0, 0.15, 0.0),
    "mire_soil":      ("#4B3B5C", 0.0, 0.10, 0.0),
    "mire_soil_dark": ("#392C47", 0.0, 0.10, 0.0),
    "mire_grass":     ("#5E9E7E", 0.0, 0.15, 0.0),
    "mire_grass_alt": ("#579676", 0.0, 0.15, 0.0),
    "mire_path":      ("#8C7B8F", 0.0, 0.10, 0.0),
    "mushroom_cap":   ("#C2549E", 0.0, 0.35, 0.0),
    "mushroom_stem":  ("#F1E3D3", 0.0, 0.20, 0.0),
    "emit_glowcap":   ("#7CF5E1", 1.6, 0.50, 0.0),
    "clay":           ("#C98B6B", 0.0, 0.20, 0.0),
    "clay_dark":      ("#A86E52", 0.0, 0.20, 0.0),
    "reed":           ("#8DB860", 0.0, 0.15, 0.0),
    "cattail":        ("#7A4E36", 0.0, 0.15, 0.0),
    # --- ember ------------------------------------------------------------------------
    "basalt":         ("#3A3540", 0.0, 0.20, 0.0),
    "ash":            ("#59515E", 0.0, 0.10, 0.0),
    "ash_alt":        ("#625A68", 0.0, 0.10, 0.0),
    "path_ember":     ("#857A7E", 0.0, 0.15, 0.0),
    "charcoal":       ("#2E2A30", 0.0, 0.10, 0.0),
    "emit_lava":      ("#FF6A2B", 2.5, 0.40, 0.0),
    "obsidian":       ("#2A2235", 0.0, 0.90, 0.0),
    "obsidian_sheen": ("#4A3D63", 0.0, 0.90, 0.0),
    "emit_ember":     ("#FFB13B", 2.0, 0.40, 0.0),
    # --- ores / metals ----------------------------------------------------------------
    "gold":           ("#FFC83D", 0.0, 0.70, 0.6),
    "gold_dark":      ("#E0A020", 0.0, 0.65, 0.6),
    "iron":           ("#B8C2CC", 0.0, 0.60, 0.5),
    "coal":           ("#2E2E33", 0.0, 0.30, 0.0),
    "metal":          ("#8E9AA6", 0.0, 0.55, 0.5),
    "metal_dark":     ("#5F6A77", 0.0, 0.50, 0.5),
    "steel":          ("#7F93B0", 0.0, 0.70, 0.6),
    # --- crafted ----------------------------------------------------------------------
    "plank":          ("#C08A55", 0.0, 0.15, 0.0),
    "plank_dark":     ("#8A5A35", 0.0, 0.15, 0.0),
    "rope":           ("#D8C79A", 0.0, 0.10, 0.0),
    "brick":          ("#C4573E", 0.0, 0.15, 0.0),
    "cloth":          ("#E8E0D0", 0.0, 0.15, 0.0),
    "cloth_red":      ("#D9534F", 0.0, 0.15, 0.0),
    "cloth_blue":     ("#4F8FD9", 0.0, 0.15, 0.0),
    "cloth_yellow":   ("#F2C14E", 0.0, 0.15, 0.0),
    "glass":          ("#BFEFFF", 0.0, 0.90, 0.0),
    "jam":            ("#B8325A", 0.0, 0.60, 0.0),
    "stew":           ("#C9772F", 0.0, 0.50, 0.0),
    "ceramic":        ("#F4EBDD", 0.0, 0.45, 0.0),
    "ceramic_blue":   ("#6FA8DC", 0.0, 0.45, 0.0),
    # --- magic ------------------------------------------------------------------------
    "emit_glim":      ("#FFE66B", 1.4, 0.60, 0.0),
    "emit_star":      ("#B9A6FF", 1.8, 0.60, 0.0),
    "emit_fire":      ("#FF9A3C", 2.5, 0.30, 0.0),
    "emit_wisp":      ("#9EF0FF", 1.4, 0.40, 0.0),
    "emit_beacon":    ("#8FF7FF", 2.2, 0.60, 0.0),
    "gloom":          ("#2B1D3A", 0.0, 0.35, 0.0),
    "gloom_light":    ("#4A3560", 0.0, 0.35, 0.0),
    "emit_gloom_eye": ("#FF4FD8", 2.5, 0.50, 0.0),
    # --- characters -------------------------------------------------------------------
    "sprig_body":     ("#FFF4DC", 0.0, 0.30, 0.0),
    "sprig_cheek":    ("#FF9AA2", 0.0, 0.30, 0.0),
    "sprig_leaf":     ("#6CD45A", 0.0, 0.30, 0.0),
    "sprig_foot":     ("#F2DDB8", 0.0, 0.30, 0.0),
    "eye":            ("#2B2B33", 0.0, 0.90, 0.0),
    "eye_white":      ("#FFFFFF", 0.0, 0.90, 0.0),
    "beak":           ("#FFB347", 0.0, 0.30, 0.0),
    # --- sky --------------------------------------------------------------------------
    "cloud":          ("#FFFFFF", 0.0, 0.05, 0.0),
    "cloud_shade":    ("#E3ECF7", 0.0, 0.05, 0.0),
}


def hex_to_srgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def write_palette_json(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out = {}
    for k, (hx, em, sm, me) in PALETTE.items():
        out[k] = {"color": hx.upper(), "emission": float(em), "smoothness": float(sm), "metallic": float(me)}
    with open(path, "w") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    return path
