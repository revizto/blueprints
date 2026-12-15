function setDataBadge(mode){ const b=document.getElementById("bData"); if(!b) return; const map={none:["Nothing read yet","badge"],empty:["Read · nothing found","badge warnb"],reading:["Reading…","badge"],live:["Live project data","badge live"]}; const [t,c]=map[mode]||map.none; b.innerHTML='<span class="dot" aria-hidden="true"></span>'+t; b.className=c; }
function showAnalytics(on){ document.getElementById("analytics").hidden=!on; document.getElementById("emptyState").hidden=on;
  if(document.body&&document.body.classList) document.body.classList.toggle("cb-noread",!on);
  const b=document.getElementById("btnRead"); if(b){ b.className=on?"rfrsh":"btn primary"; b.textContent=on?READ_AGAIN_LABEL:READ_LABEL; }
  if(!on){ const f=document.getElementById("ctxFacts"); if(f) f.textContent="Not read yet"; }
  if(on) showTab(currentTab(),{silent:true}); }
function blankData(){ if(typeof appReset==="function") try{ appReset(); }catch(e){ try{ console.warn("[BP] appReset", e); }catch(_){} } showAnalytics(false); setDataBadge("none"); }
