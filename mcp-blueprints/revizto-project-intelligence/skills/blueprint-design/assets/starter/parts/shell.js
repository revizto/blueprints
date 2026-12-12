function prodMoreSet(open){
  const top=document.querySelector("header.top"), m=document.getElementById("btnMore"); if(!top||!m) return;
  if(open) top.classList.add("navopen"); else top.classList.remove("navopen");
  m.setAttribute("aria-expanded", open?"true":"false");
}
function prodMoreOpen(){ const top=document.querySelector("header.top"); return !!(top&&top.classList.contains("navopen")); }
(function(){
  const m=document.getElementById("btnMore"), nav=document.getElementById("prodnav"); if(!m||!nav) return;
  m.onclick=()=>{ const o=!prodMoreOpen(); prodMoreSet(o);
    if(o){ const f=document.getElementById("btnAbout"); if(f&&f.focus) try{ f.focus(); }catch(e){} } };
  nav.addEventListener("click",e=>{ if(e.target&&e.target.closest&&e.target.closest("button")) prodMoreSet(false); });
  document.addEventListener("keydown",e=>{ if(e.key==="Escape"&&prodMoreOpen()){ prodMoreSet(false); try{ m.focus(); }catch(x){} } });
})();
(function(){const tr=document.getElementById("tabrow");if(!tr)return;const set=()=>{try{document.documentElement.style.setProperty("--tabrow-h",Math.ceil(tr.getBoundingClientRect().height)+"px");}catch(e){}};
  const onResize=()=>{ try{ if(typeof window.addEventListener==="function") window.addEventListener("resize",set); }catch(e){} };
  set();try{if(typeof ResizeObserver==="function")new ResizeObserver(set).observe(tr);else onResize();}catch(e){onResize();}})();
document.addEventListener("click",e=>{
  const g=e.target&&e.target.closest?e.target.closest("#cbPulse,[data-go]"):null; if(!g) return;
  const v=g.id==="cbPulse"?(APP_TABS[0]||{}).id:g.getAttribute("data-go");
  if(v&&typeof showTab==="function"&&document.getElementById("tab-"+v)){ e.preventDefault(); showTab(v); }
});
if(document.body&&document.body.classList) document.body.classList.add("cb-noread");
document.querySelectorAll(".infobtn").forEach(b=>b.addEventListener("click",()=>{const t=document.getElementById(b.getAttribute("aria-controls"));const o=t.classList.toggle("open");b.setAttribute("aria-expanded",o);}));
