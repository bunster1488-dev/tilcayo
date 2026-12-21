"""Change just the Android manifest version of the unsigned, pinned Play APK."""
import re, sys, struct, zipfile
from pathlib import Path
name_arg, code_arg = sys.argv[3:] or ('3.9.80','3000001')
if not re.fullmatch(r'3\.9\.(?:8[0-9]|9[0-9])',name_arg):
    raise SystemExit('Version name must be 3.9.80–3.9.99 with this baseline')
if not re.fullmatch(r'[0-9]+',code_arg) or int(code_arg) != 3000001 + int(name_arg.rsplit('.',1)[1]) - 80:
    raise SystemExit('Version code must match name: 3.9.80=3000001, increment both together')
def update(data):
    b=bytearray(data)
    def u16(i): return struct.unpack_from('<H', b, i)[0]
    def u32(i): return struct.unpack_from('<I', b, i)[0]
    assert u16(0)==3 and u32(4)==len(b)
    names=[]; manifest=False; count=0
    i=u16(2)
    while i<len(b):
        t,h,n=u16(i),u16(i+2),u32(i+4)
        assert h>=8 and n>=h and i+n<=len(b)
        if t==1:
            strings=u32(i+8); utf8=bool(u32(i+16)&0x100); start=i+u32(i+20)
            def length(j):
                if utf8:
                    a=b[j]; return (((a&127)<<8)|b[j+1],j+2) if a&128 else (a,j+1)
                a=u16(j); return (((a&32767)<<16)|u16(j+2),j+4) if a&32768 else (a,j+2)
            for x in range(strings):
                j=start+u32(i+h+4*x)
                num,j=length(j)
                if utf8: num,j=length(j)
                else: num*=2
                enc='utf-8' if utf8 else 'utf-16le'
                names.append((bytes(b[j:j+num]).decode(enc),j,num,enc))
        if t==0x0102:
            e=i+h
            if names[u32(e+4)][0]=='manifest':
                assert not manifest; manifest=True
                off,stride,attrs=u16(e+8),u16(e+10),u16(e+12)
                for a in range(e+off,e+off+attrs*stride,stride):
                    name=names[u32(a+4)][0]
                    if name=='versionCode':
                        assert b[a+15]==0x10 and u32(a+16)==3000000 and u32(a+8)==0xffffffff
                        struct.pack_into('<I',b,a+16,int(code_arg)); count+=1
                    if name=='versionName':
                        assert b[a+15]==3
                        raw=u32(a+8); typed=u32(a+16)
                        assert raw in (typed,0xffffffff)
                        old,j,num,enc=names[typed]
                        assert old=='3.9.75'
                        replacement=name_arg.encode(enc)
                        assert len(replacement)==num
                        b[j:j+num]=replacement; count+=1
        i+=n
    assert manifest and count==2
    return bytes(b)
source,dest=map(Path,sys.argv[1:3])
with zipfile.ZipFile(source) as a, zipfile.ZipFile(dest,'w') as z:
    for item in a.infolist():
        payload=a.read(item)
        z.writestr(item,update(payload) if item.filename=='AndroidManifest.xml' else payload)
