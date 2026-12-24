"""Huracan EVO, front fascia. All design dimensions in millimetres."""
from pathlib import Path
import runpy
BASE=Path(__file__).resolve().parents[1]/'step00b'
prev=runpy.run_path(str(BASE/'config.py'))
MID=prev['MID']
ARCH=prev['ARCH']
WHEEL_X=prev['WHEEL_X']
TYRE=prev['PREV']['RADII'][0]
PANEL_GAP=4.1
SKIN=2.6
RED_EDGE=True
GRILLE_PITCH=25
HERO_YAW=32
HERO_ALT=13.5
POWER=1.0
HERO_LENS=63
SAMPLES=22
RESOLUTION=(1600,960)

