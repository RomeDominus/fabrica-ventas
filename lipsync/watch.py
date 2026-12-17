#!/usr/bin/env python3
"""Espera hasta ~27 min a que el kernel salga de 'queued'. Imprime transiciones."""
import json, time, urllib.request, sys
TOK = open('/home/user/factibilidad-cine-cpu/.privado/kaggle_token.txt').read().strip()
URL = "https://www.kaggle.com/api/v1/kernels/status?userName=diseodesarrollo&kernelSlug=a14-lipsync-latentsync"
deadline = time.time() + 27*60
last = None
while time.time() < deadline:
    req = urllib.request.Request(URL, headers={"Authorization": f"Bearer {TOK}"})
    try:
        s = json.loads(urllib.request.urlopen(req, timeout=30).read())
        st = s.get('status'); msg = s.get('failureMessage','')
    except Exception as e:
        st, msg = 'ERR', str(e)[:80]
    if st != last:
        print(time.strftime('%H:%M:%S', time.gmtime()), "→", st, msg, flush=True)
        last = st
    if st in ('running','complete','error','cancel'):
        print("FINAL:", st, msg, flush=True); sys.exit(0)
    time.sleep(45)
print("aún en cola tras la ventana", flush=True)
