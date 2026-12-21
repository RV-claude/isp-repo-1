/* Shared by the live console and the broker prototype: which TradeGuard server to call, the saved sign-in, and api(). */
const q=new URLSearchParams(location.search);
// same origin when the backend serves this page; otherwise ?api=https://your-host
const API_URL='https://tradeguard-5qoy.onrender.com'; // the hosted TradeGuard server; change it here if the service moves
const API=(q.get('api')||API_URL||localStorage.getItem('tg_api')||(location.protocol==='file:'||location.hostname.endsWith('github.io')?'':location.origin)).replace(/\/$/,'');
const $=id=>document.getElementById(id), esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let SIGN=null,SES=JSON.parse(localStorage.getItem('tg_session')||'null'); // SIGN: where to sign in (from the server); SES: the signed-in session
const saveSes=v=>{SES=v;v?localStorage.setItem('tg_session',JSON.stringify(v)):localStorage.removeItem('tg_session')};
{const p=new URLSearchParams(location.hash.slice(1)),t=p.get('access_token'); // coming back from Google sign-in
  if(t){let email='';try{email=JSON.parse(atob(t.split('.')[1].replace(/-/g,'+').replace(/_/g,'/'))).email||''}catch{}
    saveSes({access:t,refresh:p.get('refresh_token'),exp:Date.now()/1000+(+p.get('expires_in')||3600),email});history.replaceState(null,'',location.pathname+location.search)}}
async function sb(path,body){ // a call to Supabase's own sign-in service; the password goes there, never to our server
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
async function netFetch(url,opt){ // the free server sleeps when idle: wait for it to wake instead of failing at once
  const b=$('banner');
  for(let i=0;;i++){
    try{const r=await fetch(url,opt);if(i){b.style.display='none'}return r}
    catch(e){
      if(i>=4){b.style.display='none';throw new Error('Could not reach the TradeGuard server. Check your connection and try again in a minute.')}
      b.style.display='block';b.textContent='Waking up the TradeGuard server… the free plan sleeps when idle, so the first load can take up to a minute.';
      await new Promise(r=>setTimeout(r,[3000,6000,10000,15000][i]))}}
}
async function api(path,opt={}){
  if(!API) throw new Error('No TradeGuard server is set. Open this page from your server, or add ?api=https://your-server to the address.');
  const t=await token();
  const r=await netFetch(API+path,{...opt,headers:{'content-type':'application/json',...(t?{authorization:'Bearer '+t}:{})}});
  const j=await r.json().catch(()=>({error:'Bad reply from server'}));
  if(r.status===401){saveSes(null);const e=new Error(j.error||'Log in first.');e.auth=true;throw e}
  if(!r.ok) throw new Error(j.error||('Error '+r.status));
  return j;
}
