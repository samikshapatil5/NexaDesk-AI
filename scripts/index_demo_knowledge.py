"""Upload all fictional demo knowledge files to the running local FastAPI service."""
import urllib.request
from pathlib import Path
import uuid
import json
root=Path(__file__).resolve().parents[1]
for p in sorted((root/'data/knowledge').glob('*.txt')):
    boundary='----NexaDesk'+uuid.uuid4().hex
    data=(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{p.name}"\r\nContent-Type: text/plain\r\n\r\n'.encode()+p.read_bytes()+f'\r\n--{boundary}--\r\n'.encode())
    r=urllib.request.Request('http://127.0.0.1:8001/documents',data=data,headers={'Content-Type':'multipart/form-data; boundary='+boundary},method='POST')
    with urllib.request.urlopen(r,timeout=300) as response:
        print(p.name,json.loads(response.read()))
