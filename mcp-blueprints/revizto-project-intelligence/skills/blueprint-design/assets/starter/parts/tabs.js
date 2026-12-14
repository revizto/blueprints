const TABS=APP_TABS.map(x=>({id:x.id}));
const LS_TAB=LS_NS+"tab";
let _tabDrawn={}, _activeTab=null;
function currentTab(){ if(_activeTab) return _activeTab; try{ const v=localStorage.getItem(LS_TAB); if(TABS.some(t=>t.id===v)) return v; }catch(e){} return "overview"; }
function tabResize(){ if(typeof appResize==="function") try{ appResize(); }catch(e){} }
/* PR #16 review 9: appResize is called on every viewport change (debounced), as the hook promises */
try{ let _rzT=0; window.addEventListener("resize", function(){ clearTimeout(_rzT); _rzT=setTimeout(tabResize, 120); }); }catch(e){}
function showTab(id,opt){
  if(typeof fileDropMissClear==="function") fileDropMissClear();   
  const t=TABS.find(x=>x.id===id)||TABS[0]; id=t.id; _activeTab=id;
  TABS.forEach(x=>{
    const btn=document.getElementById("tab-"+x.id), pan=document.getElementById("panel-"+x.id);
    const on=x.id===id;
    if(pan) pan.hidden=!on;
    if(btn){ btn.setAttribute("aria-selected",on?"true":"false"); btn.tabIndex=on?0:-1; }
  });
  syncFiltChip();
  try{ localStorage.setItem(LS_TAB,id); }catch(e){}
  if(typeof appOnTab==="function") try{ appOnTab(id); }catch(e){}
  const abtn=document.getElementById("tab-"+id);
  if(abtn&&abtn.scrollIntoView){ try{ abtn.scrollIntoView({block:"nearest",inline:"nearest"}); }catch(e){} }
  syncTabOverflow();
  if(!opt||!opt.silent){ if(abtn&&abtn.focus) abtn.focus(); }
}
function syncFiltChip(){
  const el=document.getElementById("filtChip"); if(!el) return;
  const n=(typeof appFilterCount==="function")?(appFilterCount()|0):0;
  el.hidden=!n; if(n) el.textContent=n+" filter"+(n===1?"":"s")+" applied";
}
function syncTabOverflow(){
  const row=document.getElementById("tablist")||document.getElementById("tabrow"); if(!row) return;
  const ovf=row.scrollWidth>row.clientWidth+1;
  if(row.classList) ovf?row.classList.add("ovf"):row.classList.remove("ovf");
}
function tabsInit(){
  const row=document.getElementById("tablist")||document.getElementById("tabrow"); if(!row) return;
  TABS.forEach(x=>{ const b=document.getElementById("tab-"+x.id); if(b) b.addEventListener("click",()=>showTab(x.id)); });
  row.addEventListener("keydown",e=>{
    const i=TABS.findIndex(x=>x.id===(_activeTab||currentTab())); if(i<0) return;
    let n=null;
    if(e.key==="ArrowRight") n=(i+1)%TABS.length;
    else if(e.key==="ArrowLeft") n=(i-1+TABS.length)%TABS.length;
    else if(e.key==="Home") n=0;
    else if(e.key==="End") n=TABS.length-1;
    if(n!==null){ e.preventDefault(); showTab(TABS[n].id); }
  });
  showTab(currentTab(),{silent:true});
}
