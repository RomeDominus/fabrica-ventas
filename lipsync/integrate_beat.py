# -*- coding: utf-8 -*-
"""
integrate_beat.py — Sustituye el zoom lento de un beat por el clip lip-sync de LatentSync,
manteniendo grade, grano y viñeta de la película.

El clip de LatentSync es el MISMO frame de entrada (1536×864, 16:9) con la boca animada:
  - multiplicador 1536→1920 (x1.25) → plano más cerrado sobre la cara cuando habla (cut-in clásico)
  - se aplica el mismo grade/grano/viñeta del film
  - se empalma: [0, at) original + clip animado (sdur) + [at+sdur, dur) original
"""
import json, os, subprocess, sys, shutil
import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()
BUILD = '/home/user/build'
CLIPS = f'{BUILD}/clips'
ORIG  = f'{BUILD}/clips_orig'
os.makedirs(ORIG, exist_ok=True)

GRADE = "eq=contrast=1.07:saturation=0.90:brightness=-0.012"
GRAIN = "noise=alls=5:allf=t"
VIGN  = "vignette=PI/4.6"
OUTFMT = "format=yuv420p"
FPS = 24

def run(cmd, timeout=2400):
    r = subprocess.run(cmd, capture_output=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode()[-1500:])
    return r

def probe_dur(path):
    r = subprocess.run([FF, '-i', path], capture_output=True)
    for line in r.stderr.decode().splitlines():
        if 'Duration:' in line:
            t = line.split('Duration:')[1].split(',')[0].strip()
            h, m, s = t.split(':')
            return int(h)*3600 + int(m)*60 + float(s)
    return None

def build_beat(bid, ls_mp4):
    TL = json.load(open(f'{BUILD}/timeline.json'))
    beat = next(b for b in TL['beats'] if b['id'] == bid)
    dur = float(beat['dur'])
    seg = beat['segs'][0]
    at = float(seg['at'])
    sdur = float(seg['dur'])
    out = f'{CLIPS}/beat_{bid}.mp4'
    bak = f'{ORIG}/beat_{bid}.mp4'
    if not os.path.exists(bak):
        shutil.copy2(out, bak)
    ls_dur = probe_dur(ls_mp4)
    print(f'[{bid}] beat dur={dur} · seg at={at} sdur={sdur} · ls clip dur={ls_dur:.2f}')
    if ls_dur + 0.05 < sdur:
        print(f'  AVISO: clip más corto ({ls_dur:.2f} < {sdur}) — usaré sdur={min(sdur, ls_dur)}')
        sdur = min(sdur, ls_dur)
    # 1. clip animado 1920x1080 con el look de la película
    ls_v = f'{BUILD}/clips/_ls_{bid}.mp4'
    run([FF,'-y','-i',ls_mp4,
         '-vf', f'scale=1920:1080:flags=lanczos,{GRADE},{GRAIN},{VIGN},{OUTFMT}',
         '-t', f'{sdur:.3f}', '-r', str(FPS),
         '-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p',
         '-profile:v','high','-g','48','-keyint_min','48','-sc_threshold','0','-an', ls_v])
    # 2. empalme: orig[0:at] + ls + orig[at+sdur:dur]
    fc = (f"[0:v]trim=0:{at:.3f},setpts=PTS-STARTPTS[a];"
          f"[1:v]setpts=PTS-STARTPTS[b];"
          f"[0:v]trim={at+sdur:.3f}:{dur:.3f},setpts=PTS-STARTPTS[c];"
          f"[a][b][c]concat=n=3:v=1:a=0[v]")
    run([FF,'-y','-i',bak,'-i',ls_v,'-filter_complex',fc,'-map','[v]',
         '-t', f'{dur:.3f}', '-r', str(FPS),
         '-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p',
         '-profile:v','high','-g','48','-keyint_min','48','-sc_threshold','0','-an', out])
    print(f'[{bid}] nuevo clip {os.path.getsize(out)//1024} KB, dur={probe_dur(out):.3f}')

if __name__ == '__main__':
    build_beat(sys.argv[1], sys.argv[2])
