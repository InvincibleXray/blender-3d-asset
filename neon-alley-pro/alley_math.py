"""Shared parametric curved alley spine helpers (used consistently across Layers 1..8).

Coordinate convention:
  s       = distance along street centerline in meters (-4 .. 68)
  lateral = signed cross-street offset in meters (negative = left side, positive = right side)
  z       = vertical height above street surface in meters
"""

import math
from mathutils import Vector


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / max(1e-6, edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def alley_center_x(s: float, cfg) -> float:
    """Smooth centerline X(s): subtle S-curve foreground sweeping cleanly into an open rightward bend."""
    # Gentle foreground left sway (-0.28m around s=14m), main curve right, then smooth open bend beyond s=46m
    sway_left = -0.28 * math.sin(math.pi * _smoothstep(0.0, 22.0, s))
    bend_right = cfg.curve_end_x * (_smoothstep(cfg.curve_start_s, cfg.alley_length + 4.0, s) ** 1.35)
    open_turn = 3.6 * (_smoothstep(46.0, cfg.alley_length + 14.0, s) ** 1.25)
    return sway_left + bend_right + open_turn


def alley_half_width(s: float, cfg) -> float:
    """Slightly wider foreground opening (~4.3m) tapering subtly into narrow back canyon (~3.45m)."""
    taper = _smoothstep(0.0, cfg.alley_length, s)
    w = cfg.alley_width_front * (1.0 - taper) + cfg.alley_width_back * taper
    return 0.5 * w


def alley_tangent(s: float, cfg) -> Vector:
    """Unit tangent vector along centerline at distance s."""
    ds = 0.05
    dx = alley_center_x(s + ds, cfg) - alley_center_x(s - ds, cfg)
    v = Vector((dx, 2.0 * ds, 0.0))
    return v.normalized()


def alley_yaw(s: float, cfg) -> float:
    """Z-rotation angle (radians) aligning local +Y axis with alley tangent at s."""
    tan = alley_tangent(s, cfg)
    return math.atan2(-tan.x, tan.y)


def alley_to_world(s: float, lateral: float, z: float, cfg) -> Vector:
    """Map (s, lateral_from_centerline, z) to world XYZ using local tangent/normal frame."""
    cx = alley_center_x(s, cfg)
    tan = alley_tangent(s, cfg)
    # Normal pointing to right (+lateral) when facing down +Y: (tan.y, -tan.x, 0)
    right = Vector((tan.y, -tan.x, 0.0))
    return Vector((cx, s, z)) + right * lateral
