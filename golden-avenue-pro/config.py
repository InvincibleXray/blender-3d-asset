"""Editable master configuration for Golden-Hour Japanese Urban Avenue (`golden-avenue-pro`).

Dual-timestamp CV-calibrated Stage 1 geometry & trajectory matched against `Dgu3GaZBxl6`
at `t=3.30s`, `4.50s` (`f_4.5`), `4.80s`, and `15.50s` (`f_15.5`).
"""

from dataclasses import dataclass, field


@dataclass
class AvenueConfig:
    # Project metadata
    slug: str = "golden-avenue-pro"
    fps: int = 24
    res_x: int = 1080
    res_y: int = 1920
    total_duration_sec: float = 28.8

    # Layer progression schedule (seconds matching Dgu3GaZBxl6 pacing)
    hook_duration_sec: float = 3.15
    layer_durations_sec: list[float] = field(
        default_factory=lambda: [1.75, 2.20, 2.15, 2.55, 2.70, 2.30, 6.50, 5.50]
    )

    # True 4-lane divided Japanese urban avenue (1 Blender unit = 1 meter)
    # Photogrammetric least-squares fit (0.578% RMSE) across t=3.3s, 4.5s, 4.8s, 15.5s
    avenue_length: float = 215.0
    road_width: float = 15.18
    sidewalk_width: float = 3.10
    sidewalk_left_width: float = 3.40     # Wide left pedestrian walk (-7.59..-10.99m)
    sidewalk_right_width: float = 2.75    # Compact right walk (+7.59..+10.34m)
    curb_height_m: float = 0.17
    median_lat_m: float = 1.05            # 2-lane+shoulder left bound, 2-lane southbound right bound
    median_width_m: float = 0.86
    median_end_s_m: float = 59.13         # Center median runs to crosswalk nose before bridge gap
    curve_start_s: float = 38.48
    curve_end_s: float = 103.07
    curve_angle_deg: float = 28.75

    # Zero-pitch HORIZONTAL-fit full-frame camera rig (90.0 deg plumb verticals)
    cam_lens_mm: float = 28.65
    cam_sensor_width_mm: float = 36.0
    cam_height_m: float = 2.58
    cam_lateral_start_m: float = -9.977   # 4.5s -> -9.635m; 15.5s -> -8.800m (exact 1.83x slope scaling)
    cam_lateral_end_m: float = -7.95      # Approaches -7.84m rail cleanly without crossing curb
    cam_s_start_m: float = 19.58
    cam_s_end_m: float = 31.99            # 4.5s -> 21.52m; 15.5s -> 26.26m (~0.431 m/s smooth walk)
    cam_yaw_start_deg: float = 26.61      # 4.5s -> 27.51 deg; 15.5s -> 29.73 deg (+0.201 deg/s)
    cam_yaw_end_deg: float = 32.40
    cam_shift_y: float = +0.0145          # Compensates +0.21m cam height so horizon/bridge stay locked

    # Preview & render settings
    preview_engine: str = "CYCLES"
    preview_samples: int = 32
    bevel_width_m: float = 0.035
    bevel_segments: int = 2

    # Slim twin-rail guardrails (left curb, center median, right curb) & overpass skybridge
    rail_offset_from_curb_m: float = 0.25
    rail_post_spacing_m: float = 2.10
    rail_height_m: float = 0.68           # +0.17m curb = 0.85m above street
    overpass_s_m: float = 110.26
    overpass_clear_z_m: float = 5.21
    overpass_deck_h_m: float = 2.27

    # Layer 1 Blockout sculpted clay palette
    clay_sky_rgba: tuple = (0.115, 0.118, 0.124, 1.0)
    clay_road_rgba: tuple = (0.115, 0.118, 0.124, 1.0)
    clay_sidewalk_rgba: tuple = (0.190, 0.195, 0.204, 1.0)
    clay_wall_light_rgba: tuple = (0.40, 0.41, 0.43, 1.0)
    clay_wall_mid_rgba: tuple = (0.30, 0.31, 0.33, 1.0)
    clay_wall_dark_rgba: tuple = (0.16, 0.165, 0.18, 1.0)
    clay_rail_rgba: tuple = (0.50, 0.52, 0.54, 1.0)

    # Architectural lots calibrated to 28.65mm 4-lane camera (`4.5s` & `15.5s`)
    # Format: (s0, s1, setback_extra_m, total_h_m, width_depth_m, tier_h_step, style_tag)
    left_lots: list[tuple] = field(default_factory=lambda: [
        (28.0,  46.8, 0.0,  24.5,  9.5, 0.0, "tall_fore_left"),   # Extends top < 0% across x=0..4.3%, crisp edge
        (48.2,  57.5, 0.9,  20.8,  9.5, 0.0, "tall_office_a"),    # Staggered recess (+0.9m) for left canyon depth shadow
        (58.2,  69.5, 0.05, 28.8,  9.5, 0.0, "tall_office_b"),    # Forward tall block x=9..13.6%, y=18..23%
        (71.2,  83.2, 0.95, 30.2,  9.5, 0.8, "shop_apt"),         # Recessed mid tower x=14..18.7%, y=24..29%
        (85.0,  96.5, 0.25, 27.2,  9.0, 0.8, "mid_office"),       # Cascade x=19..23.3%, y=32..35%
        (98.0, 107.5, 0.6,  23.0,  9.0, 0.8, "pre_bridge_1"),
        (109.0, 119.5, 0.0, 19.5,  9.0, 0.8, "bridge_abut_left"), # Grounds left overpass end cleanly
    ])

    right_lots: list[tuple] = field(default_factory=lambda: [
        (10.0,  39.2, 0.0,  56.0, 14.0, 0.0, "hero_neon_store"),    # Front-right wing ending right at x=80%@4.5s, 88%@15.5s
        (40.2,  46.4, 1.05, 62.0, 14.0, 0.0, "hero_glass_tower"),   # Recessed +1.05m tower w/ 1m dark slot & open sky pocket
        (48.2,  58.5, 0.15, 20.5, 11.5, 0.0, "hero_tower_front"),   # Lower white front wing (y=26..31%, distinct step below rear!)
        (53.5,  69.8, 2.40, 27.8, 12.0, 0.0, "hero_tower_rear"),    # Taller rear grey tower rising above front (y=21..28%)
        (70.8,  82.2, 0.40, 23.0, 11.5, 0.8, "hero_glass_curtain"), # Stepped down facade x=46..50%, y=33..36%
        (84.5,  96.5, 0.90, 20.8, 11.0, 0.8, "recessed_apt"),       # Mid corridor x=44..47%, y=37..39%
        (98.5, 115.0, 0.00, 18.5, 11.0, 0.8, "bridge_abut_right"),  # Grounds right overpass end cleanly
        (119.0, 136.0, 0.30, 20.5, 11.0, 1.0, "post_bridge_r1"),
        (140.0, 160.0, 0.50, 18.5, 11.0, 0.8, "post_bridge_r2"),
    ])

    # Central horizon skyline + left/right post-bridge blocks + far T-junction skyline behind bridge gap
    # Format: (s_m, lat_offset_m, width_x_m, depth_y_m, h_m, has_penthouse, role_tag)
    skyline_towers: list[tuple] = field(default_factory=lambda: [
        (188.0, -17.5, 12.0, 11.5, 58.0, False, "hero_gap_tower"),      # Outside -11.5m left line; x=32..39%, y=35.5%
        (168.0, -25.0, 10.0,  9.5, 48.0, False, "left_flank_tower"),    # Outside -20.0m; x=27..32.5%, y=36.5%
        (124.0, -15.0,  7.0,  6.5, 21.0, False, "sawtooth_1"),          # Clean post-bridge left row (-11.5m outer edge)
        (134.0, -15.0,  7.0,  6.5, 24.0, False, "sawtooth_2"),
        (144.0, -15.0,  7.0,  6.5, 27.0, False, "sawtooth_3"),
        (155.0, -15.0,  7.0,  6.5, 30.0, False, "sawtooth_4"),
        (220.0, -11.0,  9.5,  9.0, 44.0, False, "far_gap_mid_left"),    # Past 215m road end: fills left side of red oval (x=39..42%)
        (226.0,  -3.5,  9.5,  9.0, 35.0, False, "far_gap_right_oval"),  # Past 215m road end: fills right bridge skyline gap (x=41..45%)
        (175.0, +15.0,  9.0,  9.0, 26.5, False, "right_gap_terracotta"),# Strictly outside +10.5m right line
    ])


CFG = AvenueConfig()
