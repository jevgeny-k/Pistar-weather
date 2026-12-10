"""Build the pinned serial dual-hat target using the upstream Makefile's flags."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess

p=argparse.ArgumentParser()
p.add_argument('source',type=Path)
p.add_argument('toolchain',type=Path)
a=p.parse_args()
src=a.source.resolve();tools=a.toolchain.resolve()
revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=src,text=True).strip()
if revision!='29ef194ad13dc817abf4b2a12bc3255a98f98a52':
    raise SystemExit('Unexpected source revision')
changed=subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=src,text=True).splitlines()
if any(name!='Config.h' for name in changed):
    raise SystemExit('Unexpected tracked source changes')
library_revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=src/'STM32F10X_Lib',text=True).strip()
if library_revision!='1debc23063f3942608e2bd62d04d5e1249c47fa3':
    raise SystemExit('Unexpected STM32 library revision')
if subprocess.check_output(['git','status','--porcelain'],cwd=src/'STM32F10X_Lib',text=True).strip():
    raise SystemExit('STM32 library has local changes')
shutil.copyfile(src/'configs/MMDVM_HS_Dual_Hat.h',src/'Config.h')
(src/'GitVersion.h').write_text('#define GITVERSION "'+revision[:7]+'"\n')
out=src/'local-build';out.mkdir(exist_ok=True)
lib=src/'STM32F10X_Lib'
sources=sorted(src.glob('*.cpp'))
for folder in ('STM32F10x_StdPeriph_Driver/src','Device','Device/startup'):
    sources+=sorted((lib/folder).glob('*.c'))
mc=['-mcpu=cortex-m3','-march=armv7-m','-mthumb','-Wall','-Wextra']
incs=['-I'+str(t) for t in (src,lib/'CMSIS',lib/'Device',lib/'STM32F10x_StdPeriph_Driver/inc',lib/'usb/inc')]
defs=['-DUSE_STDPERIPH_DRIVER','-DSTM32F10X_MD','-DHSE_VALUE=8000000','-DVECT_TAB_OFFSET=0x0','-DMADEBYMAKEFILE']
common=['-Os','-ffunction-sections','-fdata-sections','-nostdlib','-DCUSTOM_NEW','-DNO_EXCEPTIONS','-Wno-unused-parameter']
commands=[]
with (out/'build.log').open('w',encoding='utf-8') as log:
    def run(command):
        commands.append([str(x) for x in command])
        r=subprocess.run(command,cwd=src,stdout=log,stderr=subprocess.STDOUT)
        log.flush()
        if r.returncode:
            print((out/'build.log').read_text()[-5000:])
            raise SystemExit(r.returncode)
    def exe(name):return str(tools/('arm-none-eabi-'+name+'.exe'))
    run([exe('gcc'),'-E','-P','-x','c','-I.',str(src/'normal.ld'),'-o',str(out/'normal.ld')])
    objects=[]
    for source in sources:
        obj=out/(source.stem+'.o');objects.append(str(obj))
        cxx=source.suffix=='.cpp'
        flags=common+(['-fno-exceptions','-fno-rtti'] if cxx else [])
        run([exe('g++' if cxx else 'gcc'),*flags,'-c',*mc,*incs,*defs,str(source),'-o',str(obj)])
    elf=out/'hs_dual_hat.elf';binary=out/'hs_dual_hat.bin'
    run([exe('g++'),*objects,'-Os','--specs=nano.specs','--specs=nosys.specs','-Wl,--gc-sections',
         '-Wl,-Map='+str(out/'hs_dual_hat.map'),'-T',str(out/'normal.ld'),*mc,'-o',str(elf)])
    run([exe('objcopy'),'-O','binary',str(elf),str(binary)])
data=binary.read_bytes()
stack,reset=struct.unpack_from('<II',data)
if not (len(data)<=65536 and 0x20000000<stack<=0x20005000):
    raise SystemExit('Invalid ROM size or stack vector')
if not (reset&1 and 0x08000000<reset<0x08010000):
    raise SystemExit('Invalid reset vector')
if b'MMDVM_HS_Dual_Hat-v1.6.5 20261203 14.7456MHz dual ADF7021' not in data:
    raise SystemExit('Unexpected firmware identity')
manifest=dict(revision=revision,library_revision=library_revision,
              compiler=subprocess.check_output([exe('gcc'),'--version'],text=True).splitlines()[0],
              size=len(data),sha256=hashlib.sha256(data).hexdigest(),stack=hex(stack),reset=hex(reset),
              config_sha256=hashlib.sha256((src/'Config.h').read_bytes()).hexdigest(),commands=commands)
(out/'manifest.json').write_text(json.dumps(manifest,indent=2))
print(json.dumps({k:v for k,v in manifest.items() if k!='commands'},indent=2))
print(subprocess.check_output([exe('size'),str(elf)],text=True))
