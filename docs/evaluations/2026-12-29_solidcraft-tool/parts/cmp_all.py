import subprocess,sys,glob,os,json
P,S=sys.argv[1:3]; out={}
for d in sorted(glob.glob(glob.escape(P)+"/shared/mech/parts/*/*.dims.yaml")):
    m=os.path.basename(d)[:-10]; f=os.path.dirname(d)+f"/{m}.step"; j=f"{S}/cmp/{m}.json"; os.makedirs(S+"/cmp",exist_ok=True)
    r=subprocess.run([sys.executable,"scripts/cad.py","compare",f,f"{S}/parts/{m}.step","--json",j],capture_output=True,text=True,encoding="utf-8")
    e={"exit":r.returncode}
    if r.returncode==1: e["diff"]=json.load(open(j,encoding="utf-8"))["diff"]
    if r.returncode==2: e["error"]=r.stderr.strip()
    out[m]=e; print(m,r.returncode,r.stderr.strip()[-200:],flush=True)
json.dump(out,open(S+"/compare_parts.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
