"""Grouped held-out evaluation and deployment of a Logistic Regression baseline."""
from pathlib import Path
import hashlib
import json
import pickle
import time
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix

ROOT=Path(__file__).resolve().parent
TARGETS=('category','priority','sentiment')
def train():
    source=ROOT.parent/'data/tickets.csv'
    d=pd.read_csv(source).dropna(subset=['text',*TARGETS,'group'])
    groups=d[['group','category']].drop_duplicates()
    a,b=train_test_split(groups.group,test_size=.25,random_state=42,stratify=groups.category)
    tr=d[d.group.isin(a)];te=d[d.group.isin(b)]
    reports={};deployed={}
    for target in TARGETS:
        reports[target]={}
        for name,estimator in [('Logistic regression',LogisticRegression(max_iter=1000,class_weight='balanced')),('Multinomial Naive Bayes',MultinomialNB()),('Linear SVM',LinearSVC(class_weight='balanced'))]:
            pipeline=make_pipeline(TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True),estimator)
            start=time.perf_counter();pipeline.fit(tr.text,tr[target])
            fit_ms=round((time.perf_counter()-start)*1000,1)
            predicted=pipeline.predict(te.text);labels=sorted(d[target].unique())
            report=classification_report(te[target],predicted,labels=labels,output_dict=True,zero_division=0)
            reports[target][name]={'report':report,'labels':labels,'matrix':confusion_matrix(te[target],predicted,labels=labels).tolist(),'fit_ms':fit_ms}
            print(target,name,round(report['accuracy']*100,2),'%')
            if name=='Logistic regression':
                deployed[target]=pipeline.fit(d.text,d[target])
    meta={'synthetic':True,'samples':len(d),'train':len(tr),'test':len(te),'train_groups':len(a),'test_groups':len(b),'split':'Stratified by category at issue-group level (seed 42)','dataset_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'deployed':'Logistic regression'}
    (ROOT/'evaluation.json').write_text(json.dumps({'meta':meta,'tasks':reports},indent=2),encoding='utf-8')
    with open(ROOT/'models.pkl','wb') as f:pickle.dump(deployed,f)
    return meta
if __name__=='__main__':print(train())
