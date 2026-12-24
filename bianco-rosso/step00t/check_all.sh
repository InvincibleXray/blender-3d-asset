# every check of 00T, two programs at a time:  bash check_all.sh
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; one() { "$B" -b scenes/bianco-rosso_00t.blend --python-exit-code 1 -P verify.py -- $1 > "work/v_${1// /}.log" 2>&1; echo "$1 -> exit $?"; }
(one "same"; one "solid 0"; one "solid 1") & (one "fit"; one "spin"; one "solid 2") & wait
