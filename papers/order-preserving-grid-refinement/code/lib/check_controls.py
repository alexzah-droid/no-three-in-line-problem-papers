"""Entry-point failures and subdivision checks, without fetching a table."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

import audit
from trace import CHILDREN

if not __debug__:
    raise SystemExit("Run without -O")


def rejection(cmd, status, marker, **kwargs):
    r = subprocess.run(cmd, capture_output=True, text=True, **kwargs)
    assert r.returncode == status and marker in r.stderr and "Traceback" not in r.stderr, r
    print("OK rejected", marker, status)


def run(w):
    cli = [sys.executable, "-B", "verify.py", "quick", "--work-root"]
    for path in (w/"absent", audit.ROOT/"code/verify.py"):
        rejection(cli+[str(path)], 2, "--work-root "+str(path)+":", cwd=audit.ROOT)
    # Works even on hosts where UID 0 bypasses chmod.
    fail = """import errno,tempfile,verify
def denied(**kw):
    raise PermissionError(errno.EACCES,'denied')
tempfile.mkdtemp=denied
verify.main()"""
    rejection(cli[:2]+["-c", fail]+cli[3:]+[str(w)], 2, ": denied", cwd=audit.ROOT)
    rejection(cli[:2]+["-O"]+cli[2:]+[str(w)], 1, "Run without -O", cwd=audit.ROOT)
    cpp = w/"children.cpp"
    cpp.write_text("""
#include <algorithm>
#include <cstdlib>
#include <iostream>
#include <vector>
using namespace std;
void require(bool ok,const char* s){ if(!ok){cerr<<s;exit(2);} }
struct Node {int x,y,u,mask;};
int main(int argc,char** argv){
    int mode=atoi(argv[1]);
    for(int u:{0,1}) {
        int x=4,y=6,active=2;
        struct {vector<Node> next;} state;
        size_t before=0;
        state.next={{8,12,u,2},{9,13,u,2},{9-u,12+u,0,2},{9-u,12+u,1,2}};
        if(mode==1)state.next.pop_back();
        if(mode==2)state.next[3]=state.next[2];
        if(mode==3)state.next[0].u^=1;
        if(mode==4)state.next[0].mask=3;
        if(mode==5)state.next[0].x-=1;
""" + CHILDREN + "\n}}\n")
    exe = w/"test"
    subprocess.run([os.environ.get("CXX", "clang++"), "-std=c++20", cpp, "-o", exe], check=True)
    subprocess.run([exe, "0"], check=True)
    for i, marker in enumerate(["wrong arity", "duplicate child", "child outside parent",
                                "child mask", "child position"], 1):
        rejection([exe, str(i)], 2, marker)
    print("DONE controls")


if __name__ == "__main__":
    run(Path(tempfile.mkdtemp(dir=sys.argv[1] if len(sys.argv)>1 else None)).resolve())
