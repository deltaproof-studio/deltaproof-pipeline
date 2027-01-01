"""DeltaProof Manim Community Edition base styling.
Use plain Text() mobjects by default to avoid 5 GB TeX Live bloat in CI.
"""

BG_OBSIDIAN = "#070D19"
PRIMARY_COBALT = "#3B82F6"
PRIMARY_SKY = "#38BDF8"
ACCENT_EMERALD = "#10B981"
ALERT_AMBER = "#F59E0B"
TEXT_PRIMARY = "#F8FAFC"
GRID_LINE = "#1E293B"


def configure_deltaproof_scene(scene):
    scene.camera.background_color = BG_OBSIDIAN
    return scene
