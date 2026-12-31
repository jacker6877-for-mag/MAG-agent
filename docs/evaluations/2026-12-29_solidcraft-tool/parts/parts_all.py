import subprocess,sys,glob,os,time
P,S=sys.argv[1:3]; os.makedirs(S,exist_ok=True); n=ok=0
for d in sorted(glob.glob(glob.escape(P)+"/shared/mech/parts/*/*.dims.yaml")):
    n+=1; m=os.path.basename(d)[:-10]; t=time.time()
    r=subprocess.run([sys.executable,"scripts/solidcraft/make_part.py",d,f"{S}/{m}.step"],capture_output=True,text=True,encoding="utf-8")
    ok+=r.returncode==0; print(m,r.returncode,round(time.time()-t,1),"" if r.returncode==0 else (r.stdout+r.stderr).strip()[-250:],flush=True)
print("dims",n,"종료 코드 0:",ok)
