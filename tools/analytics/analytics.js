/* ABC Research Alert: opt-in, non-advertising GA4 analytics. */
(()=> {
  const id='G-4D5KQF9Z28', key='abcra_analytics_consent';
  let enabled=false;
  const choice=()=>{try{return localStorage.getItem(key)}catch{return null}};
  const save=(v)=>{try{localStorage.setItem(key,v)}catch{}};
  function start(){
    if(enabled)return; enabled=true;
    window['ga-disable-'+id]=false;
    window.dataLayer=window.dataLayer||[];
    window.gtag=function(){window.dataLayer.push(arguments)};
    gtag('consent','default',{analytics_storage:'granted',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    gtag('js',new Date());
    gtag('config',id,{allow_google_signals:false,allow_ad_personalization_signals:false,page_location:location.origin+location.pathname});
    const s=document.createElement('script');s.async=true;s.src='https://www.googletagmanager.com/gtag/js?id='+id;
    document.head.append(s);
  }
  function stop(){
    window['ga-disable-'+id]=true;
    if(window.gtag)gtag('consent','update',{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    for(const c of document.cookie.split(';')){
      const n=c.split('=')[0].trim();
      if(n==='_ga'||n.startsWith('_ga_'))for(const d of ['', '; domain='+location.hostname, '; domain=.'+location.hostname])document.cookie=n+'=; Max-Age=0; path=/'+d;
    }
  }
  if(choice()==='yes')start();
  document.addEventListener('DOMContentLoaded',()=>{
    const footer=document.querySelector('footer');if(!footer)return;
    const box=document.createElement('div');box.className='wrap';box.style.cssText='padding:8px 0;font-size:.82rem;display:flex;gap:10px;align-items:center;flex-wrap:wrap';
    const label=document.createElement('span');const link=document.createElement('a');link.href='/privacy/';link.textContent='Analytics privacy';
    const yes=document.createElement('button'),no=document.createElement('button');
    yes.type=no.type='button';yes.textContent='Allow analytics';no.textContent='Decline analytics';
    for(const b of [yes,no])b.style.cssText='font:inherit;padding:4px 8px;cursor:pointer';
    function refresh(){const c=choice();label.textContent=c==='yes'?'Optional analytics enabled.':c==='no'?'Optional analytics disabled.':'Optional analytics help improve the journal.';yes.hidden=c==='yes';no.hidden=c==='no'}
    yes.onclick=()=>{save('yes');if(enabled)location.reload();else{start();refresh()}};
    no.onclick=()=>{save('no');stop();refresh()};
    box.append(label,link,yes,no);footer.append(box);refresh();
  });
})();
