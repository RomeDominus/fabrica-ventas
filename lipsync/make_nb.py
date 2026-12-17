# -*- coding: utf-8 -*-
import json, re, urllib.request

txt = open('/home/user/factibilidad-cine-cpu/.privado/Sistema/Codigo/credenciales_fabrica.txt').read()
key = re.search(r'service_role\s*:\s*(\S+)', txt).group(1)
SUPA = 'https://kxmmxatmbruutheyuelm.supabase.co'

def sign(path):
    req = urllib.request.Request(f'{SUPA}/storage/v1/object/upload/sign/lipsync/{path}?upsert=true',
        method='POST', data=b'{}', headers={'apikey': key, 'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read())
    return SUPA + '/storage/v1' + d['url']

UPLOADS = {n: sign(f'{n}_lipsync.mp4') for n in ('II13', 'V4')}
open('/home/user/lipsync/uploads_signed.json','w').write(json.dumps(UPLOADS, indent=1))
print("firmadas:", list(UPLOADS), [len(u) for u in UPLOADS.values()])
