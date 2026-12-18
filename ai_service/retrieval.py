"""FAISS semantic retrieval + BM25 lexical retrieval, fused by reciprocal rank."""
import math,re,json,threading
from pathlib import Path
from collections import Counter
import numpy as np
ROOT=Path(__file__).resolve().parent
LOCK=threading.RLock()
ENCODER=None
def embed(texts):
    global ENCODER
    if ENCODER is None:
        from sentence_transformers import SentenceTransformer
        ENCODER=SentenceTransformer('all-MiniLM-L6-v2')
    return np.asarray(ENCODER.encode(texts,normalize_embeddings=True),dtype='float32')
def tokens(text):return re.findall(r'[a-z0-9]+',text.lower())
def bm25(query,docs):
    terms=set(tokens(query));words=[tokens(d) for d in docs]
    if not words:return []
    avg=max(1,sum(map(len,words))/len(words));freq=[Counter(w) for w in words]
    scores=[]
    for w,counts in zip(words,freq):
        s=0.
        for term in terms:
            n=sum(term in c for c in freq);f=counts[term]
            if f:
                s+=math.log(1+(len(docs)-n+.5)/(n+.5))*f*2.2/(f+1.2*(.25+.75*len(w)/avg))
        scores.append(s)
    return scores
def load_chunks():
    p=ROOT/'chunks.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else []
def chunk_text(source,text,size=120,step=100):
    words=text.split()
    return [{'source':source,'text':' '.join(words[i:i+size]),'chunk':j+1} for j,i in enumerate(range(0,len(words),step))]
def rebuild(chunks):
    import faiss
    p=ROOT/'chunks.json'
    if chunks:
        vectors=embed([c['text'] for c in chunks])
        idx=faiss.IndexFlatIP(vectors.shape[1]);idx.add(vectors)
        temp=ROOT/'index.faiss.tmp';faiss.write_index(idx,str(temp))
        temp.replace(ROOT/'index.faiss')
    else:(ROOT/'index.faiss').unlink(missing_ok=True)
    tmp=ROOT/'chunks.json.tmp';tmp.write_text(json.dumps(chunks,ensure_ascii=False),encoding='utf-8');tmp.replace(p)
def search(query,strategy='hybrid',k=4):
    import faiss
    with LOCK:
        chunks=load_chunks()
        if not chunks:return []
        semantic={}
        if strategy!='keyword':
            path=ROOT/'index.faiss'
            if not path.exists():rebuild(chunks)
            idx=faiss.read_index(str(path))
            if idx.ntotal!=len(chunks):rebuild(chunks);idx=faiss.read_index(str(path))
            scores,ids=idx.search(embed([query]),min(20,len(chunks)))
            semantic={int(i):float(s) for s,i in zip(scores[0],ids[0]) if i>=0 and s>=.24}
        lexical=bm25(query,[c['text'] for c in chunks])
        lr=[i for i in sorted(range(len(chunks)),key=lambda i:lexical[i],reverse=True) if lexical[i]>0][:20]
        if strategy=='semantic':ranking=list(semantic)
        elif strategy=='keyword':ranking=lr
        else:
            fused={}
            for ranked in (list(semantic),lr):
                for rank,i in enumerate(ranked):fused[i]=fused.get(i,0)+1/(60+rank+1)
            ranking=sorted(fused,key=fused.get,reverse=True)
        hits=[];seen=set()
        for i in ranking:
            c=chunks[i]
            if (c['source'],c['text']) in seen:continue
            seen.add((c['source'],c['text']))
            hits.append({**c,'semantic_score':round(semantic.get(i,0),3),'keyword_score':round(lexical[i],3)})
            if len(hits)>=k:break
        return hits
