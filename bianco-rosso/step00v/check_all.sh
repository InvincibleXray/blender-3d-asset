#!/bin/bash
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; one(){ "$B" -b scenes/bianco-rosso_00v.blend -P verify.py -- $1 2>&1 | grep -E 'RESULT|BAD|INFO|Error|line ' ; }
for m in ${@:-same fit solid}; do one $m & done; wait; [ -z "$1" ] && one move
