"""Grows the crowns of an area's trees and writes crowns/danm14<area>.toml.

  crowns.py <work folder> <aa|ab|ac|ad>

The work folder has the original rooms in rooms14 (for aa), rooms14ab, rooms14ac and rooms14ad, and the engine's program grow-crown in bin. The crowns go to crowns14, crowns14ab and so on."""
import os,sys,glob,subprocess,time
import numpy as np
from concurrent.futures import ThreadPoolExecutor
D,A=os.path.realpath(sys.argv[1])+'/',sys.argv[2]; N='' if A=='aa' else A; PREFIX=N or 'grass'; ROOMS,CROWNS=f'rooms14{N}',f'crowns14{N}'
T=os.path.dirname(os.path.realpath(__file__))+'/'; R=T+'../../../'
sys.path.insert(0,R+'tools/remaster'); import room_file
jobs=[]
for p in sorted(glob.glob(D+ROOMS+'/*.glb')):
    h,ms=room_file.read(p); r=p.split('/')[-1][:-4]
    trunks=[(m['node'],m['points']) for m in ms if 'bendytree' in m['node']]; mine={n:[] for n,_ in trunks}
    for m in ms:
        if m['texture']=='lda_leaf02' and trunks:
            c=m['points'].mean(0); mine[min(trunks,key=lambda t:np.linalg.norm(t[1]-c,axis=1).min())[0]].append(m['node'])
    for n,P in trunks:
        if mine[n]: jobs.append((r,n,float(P[:,2].min()),float(np.ptp(P[:,2])),sorted(set(mine[n]))))
def grow(j):
    r,n,low,tall,b=j; out=D+f'{CROWNS}/{n}'
    a=subprocess.run(['python3','-B',T+'limbs.py',D+f'{ROOMS}/{r}.glb',n,out+'.limbs.json'],capture_output=True,text=True)
    c=subprocess.run([D+'bin/grow-crown','--limbs',out+'.limbs.json','--kind',T+'mod/crowns/kinds/broadtree.toml','--out',out+'.crown','--sheets',D+f'{ROOMS}/{r}.glb','--names',','.join(b),'--above',str(round(low+tall*.45,2))],capture_output=True,text=True)
    return n,a.returncode,c.returncode,(c.stdout+c.stderr).strip().split('\n')[-1][:150],(a.stderr.strip().split('\n') or [''])[-1][:150]
os.makedirs(D+CROWNS,exist_ok=True); t=time.time()
with ThreadPoolExecutor(6) as pool:
    for x in pool.map(grow,jobs): print(*x)
print(round(time.time()-t),'s')
with open(T+f'mod/crowns/danm14{A}.toml','w') as f:
    f.write(f"# The trees of danm14{A}. Their trunks and arms are the original's.\n")
    for r,n,_,_,b in jobs: f.write(f'\n[[crown]]\nfile = "{PREFIX}-{n}.crown"\nkind = "broadtree"\nroom = "{r}"\nreplaces = {str(b).replace(chr(39),chr(34))}\n')
