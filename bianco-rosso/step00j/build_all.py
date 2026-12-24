"""Rebuild 00J: python build_all.py [--geometry | --test]"""
import sys
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root)); sys.path.append(str(root.parent))
from config import PREVIOUS, OUTPUT
import geometry
from common.build import main
main(root, geometry.build, PREVIOUS, OUTPUT)
