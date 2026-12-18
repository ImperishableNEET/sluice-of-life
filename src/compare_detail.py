"""Compare the four JSNES captures for each width policy."""
from pathlib import Path
import json, subprocess, sys
import numpy as np

def compare(prefix):
    names=['base','64','uv32','uv64']
    folders=[Path('build')/(prefix+n) for n in names]
    captures=[json.loads((folder/'showcase.json').read_text()) for folder in folders]
    reference=json.loads(Path('benchmarks/fx-adaptive.json').read_text())['poses']
    output={}
    for name,d in zip(names,captures):
        poses=d['measurements']
        for a,b in zip(poses,reference,strict=True):
            assert a['name']==b['name']
            for key in ['x','y','heading','floor','gate','lift','shutter','mirrorDrone','liftDrone']:
                assert a['pose'][key]==b['pose'][key],(name,key,a,b)
        fps=[m['viewsPerSecond'] for m in poses]
        output[name]=dict(mean=round(sum(fps)/8,2),poses=poses)
        print(prefix,name,output[name]['mean'],fps)
    adaptive=prefix=='d'
    title='ADAPTIVE FX' if adaptive else '96 COLUMNS'
    dest='fx-detail'+('-adaptive' if adaptive else '')
    font=sys.argv[1].replace('\\','/').replace(':','\\:')
    vf='scale=1024:736:flags=neighbor,setsar=1,pad=1024:806:0:70:color=0x091524'
    def label(x,y,size,color,txt):
        nonlocal vf
        vf+=f",drawtext=fontfile='{font}':text='{txt}':x={x}:y={y}:fontsize={size}:fontcolor=0x{color}"
    label(24,14,24,'ffffff','SLUICE OF LIFE   /   '+title)
    label(24,44,15,'95aeca','10.74 MHz CARTRIDGE SIMULATION')
    label(720,30,18,'95aeca','FPS = EIGHT-POSE MEAN')
    for i,(key,txt) in enumerate(zip(names,['32 ROWS','64 ROWS','32 ROWS + TEXTURES','64 ROWS + TEXTURES'])):
        x,y=512*(i%2),70+368*(i//2)
        label(x+18,y+13,21,['ffffff','4ee8ec','ffc154','eca7ff'][i],txt)
        label(x+360,y+13,21,'ffffff',f"{output[key]['mean']:.2f} FPS")
    def cuts(d):
        return [m['frame'] for m in d['marks'] if m['label'][:3] in ('01-','04-','08-','12-','16a','16-','19-','21-')]+[d['frames']]
    frames=[np.memmap(folder/'video.rgb',dtype='u1',mode='r').reshape(-1,240,256,3) for folder in folders]
    timelines=list(map(cuts,captures))
    cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','512x368','-framerate','60.0988','-i','pipe:0','-f','s16le','-ar','48000','-ac','2','-ss',str(timelines[-1][0]/60.0988),'-i',folders[-1]/'audio.s16','-vf',vf,'-c:v','libx264','-crf','15','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart','media/'+dest+'.mp4']
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    canvas=np.empty((368,512,3),dtype='u1')
    canvas[:]=[9,21,36]
    for k,(a,b) in enumerate(zip(timelines[-1],timelines[-1][1:])):
        for j in range(b-a):
            for i,t in enumerate(timelines):
                x,y=256*(i%2),184*(i//2)+24
                canvas[y:y+160,x:x+256]=frames[i][min(t[k]+j,t[k+1]-1),40:200]
            proc.stdin.write(canvas.tobytes())
    proc.stdin.close()
    assert proc.wait()==0
    return output

report=dict(emulator="JSNES 3.1.0 + FX",chipHz=10738638,adaptive=compare('d'),fixed96=compare('f'))
Path('benchmarks/fx-detail.json').write_text(json.dumps(report,indent=2)+'\n',newline='\n')
