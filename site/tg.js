/* Same-origin API, Supabase session handling and shared UI helpers. */
const q=new URLSearchParams(location.search);
const API=(q.get('api')||location.origin).replace(/\/$/,'');
const $=id=>document.getElementById(id), esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let SIGN=null,SES=JSON.parse(localStorage.getItem('tg_session')||'null');
const saveSes=v=>{SES=v;v?localStorage.setItem('tg_session',JSON.stringify(v)):localStorage.removeItem('tg_session')};
{const p=new URLSearchParams(location.hash.slice(1)),t=p.get('access_token');
  if(t){let email='';try{email=JSON.parse(atob(t.split('.')[1].replace(/-/g,'+').replace(/_/g,'/'))).email||''}catch{}
    saveSes({access:t,refresh:p.get('refresh_token'),exp:Date.now()/1000+(+p.get('expires_in')||3600),email});history.replaceState(null,'',location.pathname+location.search)}}
async function sb(path,body){
  const r=await fetch(SIGN.url+'/auth/v1'+path,{method:'POST',headers:{'content-type':'application/json',apikey:SIGN.anon_key},body:JSON.stringify(body)});
  const j=await r.json().catch(()=>({}));
  if(!r.ok) throw new Error(j.error_description||j.msg||j.message||'Sign-in failed');
  return j;
}
const toSes=(j,email)=>({access:j.access_token,refresh:j.refresh_token,exp:Date.now()/1000+(j.expires_in||3600),email:j.user?.email||email});
async function token(){
  if(!SES) return '';
  if(SES.exp-30<Date.now()/1000&&SIGN){try{saveSes(toSes(await sb('/token?grant_type=refresh_token',{refresh_token:SES.refresh}),SES.email))}catch{saveSes(null)}}
  return SES?SES.access:'';
}
const inr=n=>'₹'+Number(n).toLocaleString('en-IN',{maximumFractionDigits:2});
const toastEl=()=>document.getElementById('toast');let toastT;
function toast(m,bad){const e=toastEl();e.textContent=m;e.className=bad?'bad':'';e.hidden=false;clearTimeout(toastT);toastT=setTimeout(()=>e.hidden=true,3500)}
async function api(path,opt={}){
  const t=await token();
  const r=await fetch(API+path,{...opt,headers:{'content-type':'application/json',...(t?{authorization:'Bearer '+t}:{})}});
  const j=await r.json().catch(()=>({error:'Bad reply from server'}));
  if(r.status===401){saveSes(null);const e=new Error(j.error||'Log in first.');e.auth=true;throw e}
  if(!r.ok) throw new Error(j.error||('Error '+r.status));
  return j;
}
