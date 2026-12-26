"""disk.py: which programs read and write the disk of this Mac now, in MB a second over eight seconds, the largest first. A disk that is full slows all while the processor seems to be the cause: once two daemons that read their logs anew at each step took 440 of 572 MB a second, and each step of a landing took ten times as long."""

import ctypes, subprocess, time
L=ctypes.CDLL(None)
class R(ctypes.Structure): _fields_=[("uuid",ctypes.c_uint8*16)]+[(n,ctypes.c_uint64) for n in "user sys pkg intr pageins wired resident phys start exit cuser csys cpkg cintr cpage celapsed rd wr".split()]
def look():
  got={}
  for row in subprocess.run(["ps","-axo","pid=,command="],capture_output=True,text=True).stdout.splitlines():
    p,_,c=row.strip().partition(" "); r=R()
    if L.proc_pid_rusage(int(p),2,ctypes.byref(r))==0: got[int(p)]=(r.rd,r.wr,r.user+r.sys,c)
  return got
a=look(); t=time.time(); time.sleep(8); b=look(); d=time.time()-t
rows=sorted(((b[p][0]-a.get(p,(0,0,0))[0])/d/1e6,(b[p][1]-a.get(p,(0,0,0))[1])/d/1e6,p,f"{b[p][0]/1e9:.0f} GB since its start, {b[p][3][:150]}") for p in b)
rows=[r for r in rows if r[0]+r[1]>1]
rows.sort(key=lambda r:-(r[0]+r[1]))
print(f"{d:.0f} s, read {sum(r[0] for r in rows):.0f} MB/s, written {sum(r[1] for r in rows):.0f} MB/s")
for r in rows[:22]: print(f"{r[0]:7.1f} {r[1]:7.1f} {r[2]} {r[3]}")
