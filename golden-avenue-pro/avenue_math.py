"""Shared curved urban avenue spline geometry (`avenue_math.py`).

Avenue runs straight along +Y up to `CFG.curve_start_s`, curves smoothly RIGHT (+X)
via a circular arc across `[curve_start_s, curve_end_s]` turning `CFG.curve_angle_deg`,
then continues straight along the exit tangent.
"""

import math
from mathutils import Vector


def avenue_arc_state(s: float, cfg) -> tuple[float, float, float]:
    """Return `(center_x, center_y, heading_rad)` where heading=0 points along +Y, +right (+X)."""
    cs = cfg.curve_start_s
    ce = cfg.curve_end_s
    ang_tot = math.radians(cfg.curve_angle_deg)
    if s <= cs or abs(ang_tot) < 1e-6:
        return 0.0, s, 0.0

    arc_len = max(1.0, ce - cs)
    radius = arc_len / ang_tot
    if s <= ce:
        theta = (s - cs) / radius
        cx = radius * (1.0 - math.cos(theta))
        cy = cs + radius * math.sin(theta)
        return cx, cy, theta

    cx0 = radius * (1.0 - math.cos(ang_tot))
    cy0 = cs + radius * math.sin(ang_tot)
    ds = s - ce
    cx = cx0 + ds * math.sin(ang_tot)
    cy = cy0 + ds * math.cos(ang_tot)
    return cx, cy, ang_tot


def avenue_center_x(s: float, cfg) -> float:
    return avenue_arc_state(s, cfg)[0]


def avenue_center_y(s: float, cfg) -> float:
    return avenue_arc_state(s, cfg)[1]


def avenue_dx_ds(s: float, cfg) -> float:
    theta = avenue_arc_state(s, cfg)[2]
    return math.tan(theta) if abs(math.cos(theta)) > 1e-6 else 0.0


def avenue_tangent(s: float, cfg) -> Vector:
    theta = avenue_arc_state(s, cfg)[2]
    return Vector((math.sin(theta), math.cos(theta), 0.0)).normalized()


def avenue_right_normal(s: float, cfg) -> Vector:
    """Unit vector pointing across the avenue toward the RIGHT sidewalk (+X side)."""
    theta = avenue_arc_state(s, cfg)[2]
    return Vector((math.cos(theta), -math.sin(theta), 0.0)).normalized()


def avenue_to_world(s: float, lat_offset: float, z: float, cfg) -> Vector:
    cx, cy, theta = avenue_arc_state(s, cfg)
    rnx, rny = math.cos(theta), -math.sin(theta)
    return Vector((cx + rnx * lat_offset, cy + rny * lat_offset, z))


def road_half_width(cfg) -> float:
    return 0.5 * cfg.road_width


def building_line_half_width(cfg) -> float:
    return 0.5 * cfg.road_width + cfg.sidewalk_width


def building_line_left(cfg) -> float:
    return 0.5 * cfg.road_width + getattr(cfg, "sidewalk_left_width", cfg.sidewalk_width)


def building_line_right(cfg) -> float:
    return 0.5 * cfg.road_width + getattr(cfg, "sidewalk_right_width", cfg.sidewalk_width)


def yaw_from_s(s: float, cfg) -> float:
    t = avenue_tangent(s, cfg)
    return math.atan2(-t.x, t.y)
