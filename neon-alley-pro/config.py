"""Editable master configuration for Neon Rain Alley (Blender 5.3 Pro Pipeline).

Edit any geometry, curve, camera, lighting, weather, or render setting here and re-run
scene.py. All layers (1..8) follow the shared curved street spline cleanly.
"""

from dataclasses import dataclass, field


@dataclass
class AlleyConfig:
    # Project metadata
    slug: str = "neon-alley-pro"
    fps: int = 30
    res_x: int = 1080
    res_y: int = 1920
    total_duration_sec: float = 29.6

    # Layer schedule (seconds in final 8-layer progression reel)
    hook_duration_sec: float = 2.8
    layer_durations_sec: list[float] = field(
        default_factory=lambda: [2.7, 2.8, 2.5, 2.5, 2.5, 3.0, 2.7, 8.1]
    )

    # Curved 3D street proportions (1 Blender unit = 1 meter)
    alley_length: float = 63.0
    alley_width_front: float = 4.40     # Generous foreground flare with grounded curbs
    alley_width_back: float = 3.65      # Balanced narrow canyon that still keeps upper overhangs & sky readable
    curve_start_s: float = 15.0         # Distance where alley starts sweeping smoothly right
    curve_end_x: float = 4.9            # Smooth rightward sweep around bend

    # Camera setup & continuous curved walk path across t = 0 .. total_duration_sec
    cam_lens_mm: float = 28.0
    cam_sensor_width_mm: float = 36.0
    cam_height_m: float = 1.48
    cam_lateral_offset_m: float = -0.32
    cam_s_start_m: float = 2.5
    cam_s_end_m: float = 24.0
    cam_look_ahead_m: float = 28.0
    cam_target_lateral_m: float = 0.22
    cam_target_z_m: float = 3.65        # Balances foreground street details with tall upper signage/cables

    # Preview & render settings
    preview_engine: str = "CYCLES"
    preview_samples: int = 56
    bevel_width_m: float = 0.028
    bevel_segments: int = 2

    # Editable Layer 2+ signage registry (vertical blades, wall fascias, compact hanging boxes)
    # Format: (id, side, s_m, z_center, w_across, h_tall, thick, kind, text_lines, bg_hex, border_hex, text_hex)
    # side: "L" | "R"; kind: "blade" (sticks out over street) | "wall" (flat along shop fascia) | "small"
    signs: list[tuple] = field(default_factory=lambda: [
        ("S01", "L", 7.2,  3.50, 1.85, 0.68, 0.14, "wall",  ["BAR 月"],               "#EB2416", "#FF6B3D", "#FFFFFF"),
        ("S02", "R", 6.6,  3.48, 2.05, 0.72, 0.14, "wall",  ["喫茶 COFFEE"],          "#F5F0E6", "#FFFFFF", "#3B201D"),
        ("S03", "L", 13.6, 6.62, 0.80, 2.30, 0.13, "blade", ["居","酒","屋","BAR"],            "#EE3B92", "#2CEEFF", "#FFFFFF"),
        ("S04", "L", 12.6, 3.35, 0.56, 1.48, 0.12, "blade", ["B","A","R"],                  "#090B11", "#7C74FF", "#D8DCFF"),
        ("S05", "R", 11.3, 3.32, 0.78, 0.58, 0.12, "blade", ["CAFE"],                       "#F7F5EE", "#FFFFFF", "#12151C"),
        ("S06", "R", 13.8, 6.50, 0.94, 3.10, 0.15, "blade", ["居","酒","カ","ラ","オ","ケ","BAR","ホ","テ","ル"], "#E82C1E", "#FF4FA6", "#FFFFFF"),
        ("S07", "R", 15.2, 4.15, 0.56, 1.50, 0.12, "blade", ["P","U","B"],                  "#080D14", "#1CE8FF", "#9CF8FF"),
        ("S08", "L", 19.2, 6.75, 0.90, 3.40, 0.14, "blade", ["喫","茶","占","い","HOTEL"],  "#188EE8", "#FFCC33", "#FFF6DC"),
        ("S09", "L", 23.2, 3.85, 0.56, 1.50, 0.12, "blade", ["不","動","産"],               "#E82D1E", "#FF8F66", "#FFFFFF"),
        ("S10", "R", 19.6, 3.25, 0.82, 0.60, 0.12, "blade", ["焼鳥"],                       "#FFF3D6", "#FFAE00", "#101216"),
        ("S11", "R", 21.8, 7.15, 0.80, 2.90, 0.14, "blade", ["寿","司","う","ど","ん"],     "#163B6E", "#2EF2EE", "#FFFFFF"),
        ("S12", "L", 26.2, 5.45, 0.74, 2.15, 0.13, "blade", ["カ","ラ","オ","ケ"],          "#4C147D", "#FF38CE", "#FFFFFF"),
        ("S13", "R", 27.6, 5.85, 0.72, 2.05, 0.13, "blade", ["ス","ナ","ッ","ク"],          "#0D2640", "#00E6A8", "#FFFFFF"),
        ("S14", "L", 31.8, 6.65, 0.80, 3.10, 0.14, "blade", ["ラ","ー","メ","ン"],    "#CC1818", "#FFD028", "#FFFFFF"),
        ("S15", "R", 34.4, 6.85, 0.82, 3.15, 0.14, "blade", ["飲","み","屋"],         "#144B34", "#4FE89D", "#FFFFFF"),
        ("S16", "L", 39.2, 6.70, 0.78, 2.85, 0.13, "blade", ["24H","酒","場"],        "#2E125E", "#D91EE0", "#FFFFFF"),
        ("S17", "R", 41.8, 6.35, 0.76, 2.75, 0.13, "blade", ["焼","肉","B","B","Q"],  "#9E2216", "#FFA200", "#FFFFFF"),
        ("S18", "L", 46.8, 5.45, 0.78, 2.55, 0.14, "blade", ["G","A","M","E"],        "#0C1B44", "#2ED2FF", "#FFFFFF"),
        ("S19", "R", 49.5, 6.40, 0.76, 2.65, 0.13, "blade", ["C","L","U","B"],        "#280B44", "#FF1E8A", "#FFFFFF"),
        ("S20", "L", 54.5, 6.55, 0.80, 2.90, 0.14, "blade", ["B","A","R"],            "#0E1F3E", "#FFBE0B", "#FFFFFF"),
        # Ground-floor glowing horizontal shop fascia lightboxes & mid-to-far neon depth
        ("S21", "L", 10.8, 3.72, 2.30, 0.56, 0.12, "wall",  ["らーめん・酒場"],          "#F7F2E6", "#FF7744", "#A81D16"),
        ("S22", "R", 17.6, 3.68, 2.05, 0.52, 0.12, "wall",  ["大衆酒場"],               "#C82E1E", "#FF9944", "#FFF6DC"),
        ("S23", "L", 26.8, 3.55, 2.10, 0.54, 0.12, "wall",  ["カラオケ館"],             "#EAF8FF", "#2CEEFF", "#0D1A36"),
        ("S24", "R", 36.6, 6.35, 0.70, 1.85, 0.13, "blade", ["立","呑","み"],           "#961A5E", "#FF5CC8", "#FFFFFF"),
        ("S25", "L", 42.6, 6.60, 0.72, 2.10, 0.13, "blade", ["ス","ナ","ッ","ク"],       "#144B34", "#44FFAA", "#FFFFFF"),
        ("S26", "R", 45.2, 5.75, 0.74, 2.15, 0.13, "blade", ["占","い"],                "#F07818", "#FFE066", "#FFFFFF"),
        ("S27", "L", 52.0, 5.80, 0.78, 2.20, 0.14, "blade", ["居","酒","屋"],           "#D92B1E", "#FFAA44", "#FFFFFF"),
        ("S28", "R", 56.2, 5.95, 0.76, 2.15, 0.13, "blade", ["お","で","ん"],           "#1978C8", "#66EEFF", "#FFFFFF"),
        ("S29", "L", 58.8, 6.15, 0.80, 1.85, 0.13, "blade", ["酒","場"],                "#FAF2DE", "#FFB703", "#101216"),
        ("S30", "R", 52.5, 3.20, 2.35, 0.58, 0.12, "wall",  ["深夜食堂・酒"],            "#F7F0DE", "#FF8833", "#9C1C14"),
    ])

    # Layer 2 architectural & street detail tuning
    window_sills: bool = True
    overhead_cables_count: int = 44
    streetlamp_positions_s: list[float] = field(default_factory=lambda: [16.4, 26.5, 37.5, 50.5])

    # Sculpted studio clay palette for Layer 1 (darker rich side walls + clean lighter road + crisp AO crevices)
    clay_wall_rgba: tuple = (0.50, 0.51, 0.53, 1.0)
    clay_wall_dark_rgba: tuple = (0.35, 0.36, 0.39, 1.0)
    clay_pier_rgba: tuple = (0.57, 0.58, 0.60, 1.0)
    clay_road_rgba: tuple = (0.74, 0.745, 0.76, 1.0)
    clay_curb_rgba: tuple = (0.42, 0.425, 0.445, 1.0)
    clay_sky_zenith_rgba: tuple = (0.90, 0.92, 0.95, 1.0)
    clay_sky_horizon_rgba: tuple = (0.56, 0.58, 0.63, 1.0)

    # Layer 3 — Vivid Urban Color Blocking Palette (bright daylight walls/road + saturated signs)
    color_road_hex: str = "#242A34"
    color_curb_hex: str = "#C4CCD8"
    color_shutter_hex: str = "#BCC4D0"
    color_balcony_rail_hex: str = "#1D222B"
    color_window_frame_hex: str = "#2A303A"
    color_window_glass_hex: str = "#182B40"
    color_awning_left_hex: str = "#C4291E"
    color_awning_right_hex: str = "#B0271D"
    color_crate_blue_hex: str = "#1F4794"
    color_crate_red_hex: str = "#A82C24"
    color_bike_frame_hex: str = "#CF221C"
    color_lantern_hex: str = "#FFF2D8"
    color_building_palette_hex: list[str] = field(default_factory=lambda: [
        "#9BA2AE",  # crisp light urban concrete
        "#C8B8A2",  # warm daylight sand plaster
        "#B04835",  # vivid terracotta brick
        "#768294",  # clean mid slate blue-grey
        "#B6BAC2",  # airy pale slab
        "#647082",  # architectural steel grey
        "#BA7258",  # warm clay masonry
        "#8C94A0",  # balanced urban concrete
    ])

    # Bold "Up-Down" sculpted architectural lots along curved street distance s
    # Format: (s0, s1, total_h, base_inset, upper_z, overhang_dist, has_shop_alcove, mid_ledge_z)
    left_lots: list[tuple] = field(default_factory=lambda: [
        (0.0,   7.8,  19.5, 0.00, 8.2,  0.48, True,  3.8),   # Lot 1L: crisp foreground alcove + 3F ledge
        (7.8,   15.2, 24.5, 0.36, 10.2, 0.68, True,  4.4),   # Lot 2L: recessed bay + staggered overhang
        (15.2,  22.8, 15.8, -0.10, 7.0, 0.56, True,  3.5),   # Lot 3L: lower building step (up-down sky break)
        (22.8,  30.6, 26.0, 0.26, 12.0, 0.76, True,  4.2),   # Lot 4L: tall canyon tower
        (30.6,  38.2, 18.6, 0.04, 8.8,  0.74, True,  3.9),   # Lot 5L: entering bend
        (38.2,  45.8, 22.8, 0.28, 10.6, 0.98, False, 4.5),   # Lot 6L: heavy dark cantilever sweeping over bend
        (45.8,  53.8, 14.2, -0.06, 7.4, 0.95, False, 3.6),   # Lot 7L: stepped low block + dark upper projection
        (53.8,  63.0, 21.5, 0.16, 11.0, 1.05, False, 4.2),   # Lot 8L: far curve closing mass
    ])

    right_lots: list[tuple] = field(default_factory=lambda: [
        (0.0,   7.4,  21.0, 0.00, 8.6,  0.45, True,  3.7),   # Lot 1R: open upper slot letting bright sky pour in
        (7.4,   14.8, 16.0, 0.40, 7.2,  0.60, True,  3.9),   # Lot 2R: stepped-down shop block (clear up-down silhouette)
        (14.8,  22.4, 24.8, -0.08, 10.4, 0.72, True, 4.4),   # Lot 3R: tall bold massing
        (22.4,  30.2, 19.0, 0.24, 8.2,  0.64, True,  3.8),   # Lot 4R: recessed mid facade
        (30.2,  37.8, 25.4, 0.06, 11.4, 0.78, False, 4.3),   # Lot 5R: tall tower outside curve
        (37.8,  45.6, 16.8, 0.34, 7.8,  0.68, True,  3.6),   # Lot 6R: stepped-down bay opening view to curve bend
        (45.6,  53.6, 22.4, -0.04, 10.0, 0.88, False, 4.1),  # Lot 7R: outer curve wall with cantilevered upper volume
        (53.6,  63.0, 18.2, 0.14, 9.2,  0.76, False, 3.8),   # Lot 8R: far corner curving out of sight
    ])

    # Layer 7 — Wet Street, Mirror Puddles, Fading Ripples & Backlit Falling Rain
    rain_count: int = 13500
    rain_fall_speed: float = 8.4
    rain_wind_x: float = 0.72
    rain_wind_y: float = 0.20
    rain_streak_length: float = 0.26
    rain_drop_radius: float = 0.0024
    rain_near_clear_m: float = 3.6
    rain_splash_radius: float = 0.024
    wet_porosity: float = 0.84
    puddle_coverage: float = 0.48
    puddle_scale_m: float = 2.5
    ripple_strength: float = 0.52
    wall_streak_strength: float = 0.70

    # Layer 8 — Atmospheric Haze, Local Steam Plumes & Optical Neon Bloom
    haze_density: float = 0.019
    haze_height_falloff_m: float = 24.0
    haze_anisotropy: float = 0.26
    steam_density: float = 0.30
    bloom_threshold: float = 0.62
    bloom_strength: float = 0.70
    bloom_size: float = 0.86


CFG = AlleyConfig()
