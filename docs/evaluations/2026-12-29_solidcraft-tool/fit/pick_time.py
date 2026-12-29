# I1 원인 재기: 전체 조립 설계와 CASE_만 든 설계에서 같은 view.pick 한 번의 시간
import sys,json,time
sys.path.insert(0,"scripts/solidcraft")
import measure as m
sc=m.sc
S,sf=sys.argv[1:3]
steps=json.load(open(sf,encoding="utf-8"))
def mk(name,st):
    t=time.time(); r=sc.run([m.cmd("file.insert_step",path=s["step"],name=s["name"]) for s in st]+[m.cmd("component.list",bodies=True)],save=f"{S}/{name}.sc"); print(name,"만들기",round(time.time()-t,1),flush=True); return r
def T(label,d,cmds):
    t=time.time()
    try: r=sc.run(cmds,inp=d); print(label,round(time.time()-t,1),flush=True); return r
    except Exception as e: print(label,"ERR",str(e)[:200],round(time.time()-t,1),flush=True)
case=[s for s in steps if s["name"].startswith("CASE_")]
r=mk("full",steps); mk("case",case)
ids={x["component"]:s["name"] for s,x in zip(steps,r)}
pl=m.placements(r[-1]["components"])
bodies=[(ids[t],b,p,ch) for t,p,c,ch in pl for b in c["bodies"]]
print("몸체",len(bodies),[(n,b) for n,b,_,_ in bodies if n.startswith("CASE_")])
name,b,path,ch=next(x for x in bodies if x[0]=="CASE_TRAY")
tol,mesh=m.meshes(f"{S}/case.sc",[b])
pts,edge=m.capped_samples(mesh[b],ch); print("표본",len(pts),"edge",edge,"tol",tol)
rays=[{"origin":[c[k]+.05*n[k] for k in range(3)],"dir":[-x for x in n]} for c,n in pts[:1024]]
for d in ("case","full"):
    f=f"{S}/{d}.sc"
    T(d+" 열기만",f,[m.cmd("component.list")])
    for a in (True,False):
        for n in (64,1024): T(f"{d} pick all={a} n={n}",f,[m.cmd("view.pick",rays=rays[:n],all=a)])
