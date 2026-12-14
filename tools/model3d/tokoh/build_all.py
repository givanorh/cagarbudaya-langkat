import sys, time, os
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import characters, roster
out = sys.argv[1] if len(sys.argv) > 1 else 'build'
only = sys.argv[2:] 
os.makedirs(out, exist_ok=True)
for spec in roster.ROSTER():
    if only and spec['id'] not in only: continue
    t = time.time()
    p, n, b = characters.build(spec, out)
    print(spec['id'], n, 'tris', round(os.path.getsize(p) / 1e6, 2), 'MB', round(time.time() - t, 1), 's', flush=True)
