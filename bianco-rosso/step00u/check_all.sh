#!/bin/bash
# all checks on the finished file, three Blenders at a time
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; F=scenes/bianco-rosso_00u.blend; one(){ "$B" -b $F -P verify.py -- $1 2>&1 | grep -E 'RESULT|BAD|INFO|Error|line ' ; }
if [ -n "$1" ]; then for m in "$@"; do one $m & done; wait; else one same & one fit & one rig & wait; one run & one solid & wait; fi
