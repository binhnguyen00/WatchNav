#!/usr/bin/env python3
"""Builds the jerry-snapshot tool that tools/embed-bytecode.py needs (bytecode format 24).

  git clone --depth 1 -b OpenHarmony_1.0.1_release https://github.com/openharmony/third_party_jerryscript jerry
  cd jerry && python3 /path/to/WatchNav/tools/build-jerry-snapshot.py OUTPUT_DIR
"""
import subprocess,sys,pathlib,concurrent.futures as cf
if len(sys.argv)<2: sys.exit(__doc__)
out=pathlib.Path(sys.argv[1]);extra=sys.argv[2:];out.mkdir(exist_ok=True)
src=[p for d in('jerry-core','jerry-ext','jerry-port/default') for p in pathlib.Path(d).rglob('*.c')]+[pathlib.Path('jerry-main/main-unix-snapshot.c'),pathlib.Path('jerry-main/cli.c')]
inc=['-I'+str(p) for p in [pathlib.Path('jerry-core'),*[q for q in pathlib.Path('jerry-core').rglob('*') if q.is_dir()]]]+['-Ijerry-ext/include','-Ijerry-ext/common','-Ijerry-port/default/include']
D=['-DJERRY_ES2015=0','-DJERRY_SNAPSHOT_SAVE=1','-DJERRY_SNAPSHOT_EXEC=1','-DJERRY_PARSER=1','-DJERRY_NDEBUG','-DJERRY_CPOINTER_32_BIT=0','-DJERRY_GLOBAL_HEAP_SIZE=512','-DJERRY_COMMIT_HASH="x"','-D_DARWIN_C_SOURCE',*extra]
def c(p):
    o=out/(str(p).replace('/','_')+'.o');r=subprocess.run(['cc','-std=gnu99','-O1','-w',*inc,*D,'-c',str(p),'-o',str(o)],capture_output=True,text=True);return p,o,r
with cf.ThreadPoolExecutor(6) as ex: rs=list(ex.map(c,src))
bad=[(p,r.stderr) for p,o,r in rs if r.returncode]
for p,e in bad[:5]: print(p,e[:600])
print(len(src),'files',len(bad),'failed')
r=subprocess.run(['cc',*[str(o) for p,o,r in rs if not r.returncode],'-lm','-o',str(out/'jerry-snapshot')],capture_output=True,text=True);print('link',r.returncode,r.stderr[:1500])
