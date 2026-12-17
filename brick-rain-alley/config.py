"""Master configuration for brick-rain-alley (Blender 5.3 Pro 8-Layer Pipeline).

Editable-First parameters shared across all 8 stages (`01_Model` -> `08_Post`)
plus derived Stage 0 (`00_ToyBlockout`).
"""

from dataclasses import dataclass


@dataclass
class AlleyConfig:
    slug: str = "brick-rain-alley"
    fps: int = 24
    res_x: int = 1080
    res_y: int = 1920

    # Shared Alley Envelope (meters, Metric 1.0, straight corridor along +Y)
    alley_width: float = 3.85          # Wide walkable alley matching REF foreground trapezoid & 24.3% rear gap
    alley_start_y: float = -3.00       # Behind camera so foreground edges never clip
    alley_end_y: float = 15.60         # Alley mouth / cross-street edge
    cross_street_width: float = 7.90   # Real 3D cross street + far sidewalk between alley exit & opposite building
    rear_bldg_y: float = 23.50         # Opposite apartment building set back across the 3D cross street
    left_wall_height: float = 18.00
    right_wall_height: float = 18.00
    rear_bldg_width: float = 16.00     # Wide cross-street facade spanning behind left/right alley walls
    rear_bldg_height: float = 12.35    # Scaled proportionally for 23.5m setback so 3 stories + cornice frame cleanly
    rear_bldg_depth: float = 6.00

    # Camera (AlleyCam): X=-0.32 & 34mm lens opens walkable mid-alley path cleanly matching REF
    cam_x: float = -0.32
    cam_y_start: float = 0.00
    cam_y_end: float = 0.65
    cam_z: float = 0.78
    cam_lens_mm: float = 34.0
    cam_shift_x: float = 0.0
    cam_shift_y: float = 0.068

    # Key Landmark Positions (shared across all stages)
    grate_pos: tuple = (-0.52, 3.05)         # Foreground slotted storm drain grate
    bottle_pos: tuple = (-0.82, 2.85)        # Hero wine bottle on left pavers
    left_pipe_fg_y: float = 3.15             # Left foreground stand-off drainpipe
    left_box_y: float = 4.55                 # Left wall electrical utility cabinet
    left_lamp_y: float = 6.25                # Left wall curved gooseneck streetlamp (`aligned with rear upper window & cornice`)
    left_lamp_z: float = 3.88
    left_door_y: float = 5.65                # Left side doorway recess
    trash_can_y: float = 6.35                # Left fluted trash cans + crinkled bags tucked cleanly left

    right_win_y: float = 4.65                # Upper right hero double-hung window
    right_win_z: float = 2.95
    pallet_y: float = 4.65                   # Right leaning wooden pallet
    boxes_y: float = 5.65                    # Open-flap cardboard boxes behind pallet
    ac_unit_y: float = 6.00                  # Upper right AC outdoor unit on wall brackets
    ac_unit_z: float = 5.45
    fire_escape_y_start: float = 8.00
    fire_escape_y_end: float = 13.00

    # Puddle Zones (for Stage 4 Wetness & Stage 0 Toy Blue Proxies)
    puddle_zones: tuple = (
        (-0.18, 1.85, 1.15, 0.88),
        (0.92, 3.40, 1.05, 0.62),
    )

    # Stage 1 Clay Render Aesthetics (100% PURE NEUTRAL CLAY — light crisp side bricks + zero teal)
    clay_sky_hex: str = "#7E94BC"
    clay_wall_hex: str = "#9EA2A8"
    clay_floor_hex: str = "#6B7076"
    clay_prop_hex: str = "#BCBFC4"
    clay_dark_hex: str = "#585C61"
    clay_glass_hex: str = "#939AA4"

    # Toy Blockout (Stage 0) Palette (re-derived from Stage 1 later)
    toy_pixel_w: int = 128
    toy_pixel_h: int = 228
    toy_sky_hex: str = "#6AB8F7"
    toy_brick_hex: str = "#D4653F"
    toy_rear_hex: str = "#B9A14F"
    toy_paver_light_hex: str = "#838A92"
    toy_paver_dark_hex: str = "#5D636B"
    toy_puddle_hex: str = "#4FA5F5"
    toy_dark_prop_hex: str = "#262B31"
    toy_pipe_hex: str = "#939BA2"
    toy_tan_box_hex: str = "#BF8B45"
    toy_window_dark_hex: str = "#2C3D63"
    toy_window_lit_hex: str = "#C48E2F"
    toy_blue_win_hex: str = "#3E8ED8"
    toy_bottle_hex: str = "#36C846"
    toy_lamp_gold_hex: str = "#C5AC2D"


    # Stage 4 overcast reflections and shallow water
    water_distortion: float = 0.135
    sky_radiance: float = 6.8
    street_return_w: float = 31.0


    # Stage 5 practical lights in watts and scene-linear emission strengths
    twilight: float = 0.058
    lamp_w: float = 475.0
    lamp_emission: float = 7.0
    window_w: float = 30.0
    room_emission: float = 0.19
    road_bounce_w: float = 46.0
    cool_fill_w: float = 34.0
    reflector_w: float = 95.0


    # Stage 6 visibility at 2% contrast, scattering and practical returns.
    fog_visibility_m: float = 70.0
    fog_anisotropy: float = 0.50
    fog_ambient: float = 0.049
    fog_lamp_w: float = 174.0
    fog_window_w: float = 107.0


    # Stage 7 precipitation. Wind in m/s, radius in metres.
    rain_phase_frames: int = 7  # A real impact crosses the lamp at 16.4 s.
    rain_fstop: float = 2.55
    rain_count: int = 8275
    rain_wind: float = -0.64
    rain_radius: float = 0.0029
    rain_gain: float = 0.65
    wave_gain: float = 4.6
    ring_fraction: float = 0.105
    ring_seconds: float = 0.39


CFG = AlleyConfig()
