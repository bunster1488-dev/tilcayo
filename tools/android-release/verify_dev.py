from pathlib import Path
from zipfile import ZipFile
import hashlib, re, struct, sys
original, patched, decoded=map(Path,sys.argv[1:])
expected="0278fdd5ef78ffa0d42461d6f39d52c609f2c59351bc82cfd77c5e2a7d8112ae"
assert hashlib.sha256(original.read_bytes()).hexdigest()==expected
with ZipFile(original) as a, ZipFile(patched) as b:
    assert not a.testzip() and not b.testzip()
    sig={'META-INF/MANIFEST.MF','META-INF/TILCAYO.RSA','META-INF/TILCAYO.SF'}
    assert set(a.namelist())-sig==set(b.namelist())
    assert [name for name in b.namelist() if a.read(name)!=b.read(name)]==['classes.dex']
print('APK entries: only classes.dex changed; original obsolete signatures removed')

y=decoded/'smali'/'y'
sim=(y/'x1.smali').read_text()
view=(y/'D0.smali').read_text()
def method(source,name):
    return re.search(r'^\.method [^\n]*\b'+re.escape(name)+r'\([^\n]*\n(.*?)^\.end method',source,re.M|re.S)[1]
def instr(raw):
    return [x.split('#')[0].strip() for x in raw.splitlines() if x.strip() and not x.lstrip().startswith(('.', '#'))]
def num(s):
    n=int(s,0)
    return struct.unpack('f',struct.pack('I',n))[0] if abs(n)>65535 else n
def run(raw, fields, registers=None):
    code=instr(raw); regs={'p0':fields, **(registers or {})}; ip=0; result=None
    labels={x:i for i,x in enumerate(code) if x.startswith(':')}
    while ip<len(code):
        x=code[ip]; ip+=1
        op,_,args=x.partition(' ')
        if op.startswith(':'): continue
        a=args.replace(',','').split()
        if op.startswith('iget'):
            regs[a[0]]=regs[a[1]][a[2].split('->')[1].split(':')[0]]
        elif op=='iput':
            regs[a[1]][a[2].split('->')[1].split(':')[0]]=regs[a[0]]
        elif op=='sget-object':
            regs[a[0]]=a[1].split('->')[1].split(':')[0]
        elif op.startswith('const'):
            regs[a[0]]=num(a[1])
        elif op=='sub-float':
            regs[a[0]]=regs[a[1]]-regs[a[2]]
        elif op=='cmpg-float':
            regs[a[0]]=(regs[a[1]]>regs[a[2]])-(regs[a[1]]<regs[a[2]])
        elif op=='if-ne' and regs[a[0]]!=regs[a[1]]:
            ip=labels[a[2]]
        elif op=='if-nez' and regs[a[0]]:
            ip=labels[a[1]]
        elif op=='if-gez' and regs[a[0]]>=0:
            ip=labels[a[1]]
        elif op in ('if-ne','if-nez','if-gez'):
            pass
        elif op=='invoke-static' and 'Math;->max' in x:
            result=max(regs[a[0].lstrip('{')],regs[a[1].rstrip('}')])
        elif op=='invoke-virtual' and 'tilcayoEffectiveAntigravity' in x:
            result=run(method(sim,'tilcayoEffectiveAntigravity'),fields)
        elif op=='move-result':
            regs[a[0]]=result
        elif op=='return':
            return regs[a[0]]
        else:
            raise ValueError(x)
    return fields

ag=method(sim,'tilcayoEffectiveAntigravity')
shield=method(sim,'tilcayoEffectiveShield')
w=method(sim,'w')
match=re.search(r'(    iget v5, v0, Ly/x1;->z:F\s+iget-object v6, v0, Ly/x1;->O:Ly/i;\s+if-nez v6, (:\S+).*?\n\s*\2\b)',w,re.S)
timer=match[1]
s={'O':None,'z':15.,'q':.8}
assert run(ag,s)==run(shield,s)==15.
run(timer,s,{'v0':s,'v4':0.,'p1':5.})
assert run(ag,s)==run(shield,s)==10.
s['O']=object()
for i in range(40): run(timer,s,{'v0':s,'v4':0.,'p1':1.})
assert s['z']==10. and run(ag,s)==0. and run(shield,s)==.8
s.update(O=None,q=0.)
assert run(ag,s)==run(shield,s)==10.
run(timer,s,{'v0':s,'v4':0.,'p1':10.})
assert run(ag,s)==run(shield,s)==0.
s['q']=3.
assert run(ag,s)==0. and run(shield,s)==3.
assert w.count('tilcayoEffectiveAntigravity()F')==2
assert w.count('tilcayoEffectiveShield()F')==4
assert method(sim,'y').count('tilcayoEffectiveShield()F')==2
print('DEX logic: pair active, held 40 s at boss, restored, expired together; independent shield intact')

death=method(view,'tilcayoDeathPlaying')
assert [run(death,{'I':mode,'J':struct.unpack('f',struct.pack('f',t))[0]}) for mode,t in [('c',0),('d',0),('d',.35),('d',.36),('d',1)]]==[0,1,1,0,0]
assert method(view,'onDraw').count('tilcayoDrawResult(Landroid/graphics/Canvas;)V')==1
draw=method(view,'p0')
assert draw.count('tilcayoBeginDeathTransform')==draw.count('tilcayoEndDeathTransform')==1
assert draw.index('tilcayoBeginDeathTransform')<draw.index('tilcayoEndDeathTransform')
assert '->restoreToCount(I)V' in method(view,'tilcayoEndDeathTransform')
print('DEX logic: animation shown only in DEAD for 0.36 s; drawing and results hooks present')
