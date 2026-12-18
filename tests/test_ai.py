"""Lightweight tests use deterministic mock embeddings; no model download or Gemini credentials."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ai_service'))
from fastapi.testclient import TestClient
from main import app
import retrieval
import numpy as np
from unittest.mock import patch

client=TestClient(app)
def test_predict():
    r=client.post('/predict',json={'text':'Urgent: duplicate invoice charge. I am frustrated.'})
    assert r.status_code==200
    assert {'category','priority','sentiment','details'}<=set(r.json())
    assert 0<=r.json()['details']['category']['confidence']<=1
def test_validation():
    assert client.post('/predict',json={'text':''}).status_code==422
def test_bm25():
    assert retrieval.bm25('refund invoice',['refund invoice policy','password login'])[0]>0
    assert retrieval.bm25('refund invoice',['refund invoice policy','password login'])[1]==0
def test_index_search_and_duplicate(tmp_path,monkeypatch):
    monkeypatch.setattr(retrieval,'ROOT',tmp_path)
    monkeypatch.delenv('GEMINI_API_KEY',raising=False)
    def fake_embed(texts):
        a=np.array([[float('refund' in t.lower()),float('password' in t.lower()),.1] for t in texts],dtype='float32')
        return a/np.linalg.norm(a,axis=1,keepdims=True)
    monkeypatch.setattr(retrieval,'embed',fake_embed)
    for _ in range(2):
        r=client.post('/documents',files={'file':('billing.txt',b'Refund requests take five days.')});assert r.status_code==200
    assert client.get('/documents').json()==[{'source':'billing.txt','chunks':1}]
    r=client.post('/documents',files={'file':('account.txt',b'Reset your password.')});assert r.status_code==200
    r=client.post('/search',json={'text':'refund','strategy':'hybrid'});assert r.json()['hits'][0]['source']=='billing.txt'
    r=client.post('/answer',json={'text':'refund'});assert r.status_code==200;assert r.json()['mode']=='retrieval_only'
    assert client.delete('/documents',params={'source':'billing.txt'}).status_code==200
    assert client.get('/documents').json()==[{'source':'account.txt','chunks':1}]
