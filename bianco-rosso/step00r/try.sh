# One module, one loop: bash try.sh <name> <zebra 0|1|2=both> <shot> [<shot>...]   (run inside step00r; images: work/<name>/look.png)
# Saves work/<name>.blend, then runs the checks (CPU) beside the renders (GPU, one agent at a time through a lock).
n=$1; z=$2; shift 2; B="C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"; mkdir -p work/$n
python geometry.py $n || exit 1
"$B" -b ../step00q/scenes/bianco-rosso_00q.blend --python-exit-code 1 -P scene.py -- --only=$n > work/$n/scene.log 2>&1 || { grep -A12 "Traceback" work/$n/scene.log | tail -14; exit 1; }
( for k in $(seq 1 300); do mkdir work/qa.lock 2>/dev/null && break; sleep 2; done; "$B" -b work/$n.blend --python-exit-code 1 -P verify.py -- --only=$n > work/$n/check.log 2>&1; rmdir work/qa.lock 2>/dev/null ) &
trap '[ "$(cat work/gpu.lock/who 2>/dev/null)" = $$ ] && rm -r work/gpu.lock' EXIT
for k in $(seq 1 300); do mkdir work/gpu.lock 2>/dev/null && break; sleep 2; done; echo $$ > work/gpu.lock/who
rm -f work/$n/r_*.png work/$n/z_*.png
[ "$z" != 1 ] && "$B" -b work/$n.blend -P look.py -- work/$n/r_ 0 "$@" > work/$n/look.log 2>&1
[ "$z" != 0 ] && "$B" -b work/$n.blend -P look.py -- work/$n/z_ 1 "$@" >> work/$n/look.log 2>&1
rm -r work/gpu.lock; trap - EXIT
python ../common/grid.py work/$n/look.png $(ls work/$n/r_*.png work/$n/z_*.png 2>/dev/null)
wait; grep "^FAIL\|^PASS\|Error" work/$n/check.log | cut -c1-900
