#!/usr/bin/env python3
"""Plan B: descarga los mp4 de /kaggle/working vía MCP download_notebook_output."""
import sys, json, base64, os
sys.path.insert(0, '/home/user/lipsync')
import mcp

def fetch(fname, outdir='/home/user/lipsync/out'):
    os.makedirs(outdir, exist_ok=True)
    r = mcp.call('download_notebook_output', {"request": {
        "ownerSlug": "diseodesarrollo", "kernelSlug": "a14-lipsync-latentsync",
        "filePathNullable": fname, "hasFilePath": True, "filePath": fname,
        "versionNumberNullable": None, "versionNumber": 0, "hasVersionNumber": False}}, rid=200)
    # ¿viene como content text/base64 o como uri?
    try:
        c = r['result']['content']
        for item in c:
            if item.get('type') == 'text':
                t = item['text']
                try:
                    d = json.loads(t)
                except Exception:
                    d = None
                if isinstance(d, dict):
                    print("keys:", list(d.keys()))
                    for k in ('data','content'):
                        if k in d and isinstance(d[k], str):
                            raw = base64.b64decode(d[k])
                            open(os.path.join(outdir, fname), 'wb').write(raw)
                            print("guardado", fname, len(raw)); return True
                    if 'url' in d or 'downloadUrl' in d:
                        import urllib.request
                        u = d.get('url') or d.get('downloadUrl')
                        urllib.request.urlretrieve(u, os.path.join(outdir, fname))
                        print("descargado por URL", fname); return True
                print("texto:", t[:300])
            elif item.get('type') == 'resource':
                print("resource:", json.dumps(item)[:300])
    except Exception as e:
        print("ERR", e, json.dumps(r)[:500])
    return False

if __name__ == '__main__':
    for f in sys.argv[1:]:
        fetch(f)
