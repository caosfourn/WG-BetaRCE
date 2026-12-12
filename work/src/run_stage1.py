"""Single entry point for make and for hosts without GNU make."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT/"work/src"

def main():
    os.chdir(ROOT)
    out = ROOT/"results/stage1"
    out.mkdir(parents=True,exist_ok=True)
    lock = (out/"stage1.lock").open("a+b")
    if os.name=="nt":
        import msvcrt
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    else:
        import fcntl
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    def invoke(*args, capture=False):
        return subprocess.run([sys.executable,*map(str,args)],env=env,check=True,
                              stdout=subprocess.PIPE if capture else None,text=True).stdout
    invoke("-c","import torch,numpy,pandas,scipy,yaml,sklearn,matplotlib")
    version = invoke("-VV",capture=True)
    freeze = invoke("-m","pip","freeze",capture=True)
    text = version+freeze
    path = out/"env.txt"
    if not path.exists() or path.read_text(encoding="utf8")!=text:
        tmp = path.with_suffix(".partial")
        tmp.write_text(text,encoding="utf8")
        os.replace(tmp,path)
    invoke(SRC/"test_stage1.py")
    invoke(SRC/"stage1.py","--smoke")
    invoke(SRC/"stage1.py")
    invoke(SRC/"test_stage1.py")
    invoke(SRC/"compare_stage1.py")

if __name__=="__main__":
    main()
