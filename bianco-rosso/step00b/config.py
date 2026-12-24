"""Editable Step 00B controls. Panel coordinates in mm."""
from pathlib import Path
import runpy
BASE=Path(__file__).resolve().parents[1]/'step00a'
PREV=runpy.run_path(str(BASE/'config.py'))
WHEEL_X=PREV['AXLES'][0]
MID=PREV['LENGTH']/2
ARCH=PREV['RADII'][0]+25
GAP=3.8
RIDGE_RISE=7.0
PANEL_THICKNESS=3.0
EDGE_RADIUS=.16
SUBDIV=2
SAMPLES=16
RESOLUTION=(1500,900)
POWER=1.0
HERO_YAW=39
HERO_ALT=23
HERO_LENS=62

