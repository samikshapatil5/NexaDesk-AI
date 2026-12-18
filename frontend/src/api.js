const base = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api/').replace(/\/?$/, '/');
export function session() {try{return JSON.parse(sessionStorage.getItem('nexadesk-v6')||'null')}catch{return null}}
export async function api(path, {method='GET', body, token=session()?.token, raw=false}={}) {
  let r;
  try {r=await fetch(base+path,{method,headers:{...(token?{Authorization:'Token '+token}:{}),...(body && !(body instanceof FormData)?{'Content-Type':'application/json'}:{})},body:body===undefined?undefined:body instanceof FormData?body:JSON.stringify(body)})}
  catch{throw Error('Cannot reach Django. Confirm port 8000 is running.')}
  if(!r.ok){let d;try{d=await r.json()}catch{d={}};throw Error(d.error||d.detail||(Object.keys(d).length?JSON.stringify(d):'Request failed ('+r.status+')'))}
  return raw?r.blob():r.json();
}
export const post=(path,body={})=>api(path,{method:'POST',body});
export async function download(path,filename){const blob=await api(path,{raw:true});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
