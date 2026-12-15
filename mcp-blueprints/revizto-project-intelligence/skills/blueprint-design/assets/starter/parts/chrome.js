function cfgDisclosure(){
  const n=allConnectors().length;
  return "This build declares "+n+" Revizto MCP connection"+(n===1?"":"s")+". Read tools per connection: "+CONN_TOOLS.join(", ")+". No write tool is declared.";
}
function refreshAboutBuild(){
  const st=CONNSTATE[S.conn.prefix];
  return "Version "+BUILD.version+" · Build "+BUILD.stamp+" · Terms v"+TCS_VERSION+" · "
    +(S.conn.prefix?("reading from "+connLabel(S.conn.prefix)
      +((st&&CONN_STATE_LABEL[st.state])?" · "+CONN_STATE_LABEL[st.state]:"")):"no server selected");
}
function openAbout(){
  const rec=tcsRecord(S.conn.prefix);
  showModalMsg("About "+APP_TITLE,
    '<p style="margin:0 0 12px">'+tcsEsc(refreshAboutBuild())+'</p>'
    +APP_ABOUT_HTML
    +'<p style="margin:0 0 12px" class="cmeta">'+tcsEsc(cfgDisclosure())+'</p>'
    +(rec?'<p style="margin:0" class="cmeta">Terms v'+tcsEsc(rec.v)+' accepted by '+tcsEsc(rec.name)+' on '+tcsEsc(CONN_CHROME.tcsFmtWhen(rec.at))+'.</p>'
        :'<p style="margin:0" class="cmeta">Terms not yet accepted for this server.</p>'));
}
const TOUR_KEY=LS_NS+"tour";
const TOUR_STEPS=APP_TOUR;
function tourNext(i,n){return Math.min((i|0)+1,(n|0)-1);}
function tourPrev(i){return Math.max((i|0)-1,0);}
function tourIsLast(i,n){return (i|0)===(n|0)-1;}
function tourShouldAutoStart(storageVal){return !storageVal;}
function tourDoneValue(){return "1";}
const Tour=(function(){
  let idx=0,scrim=null,spot=null,card=null,active=false,returnFocus=null,onKey=null,onResize=null,fromTab=null,tries=0;
  const reduced=()=>typeof matchMedia==="function"&&matchMedia("(prefers-reduced-motion: reduce)").matches;
  function ensureEls(){
    if(scrim)return;
    scrim=document.createElement("div");scrim.className="tour-scrim";
    spot=document.createElement("div");spot.className="tour-spot";spot.hidden=true;
    card=document.createElement("div");card.className="tour-card";card.setAttribute("role","dialog");card.setAttribute("aria-modal","true");card.setAttribute("aria-label","Product tour");card.tabIndex=-1;
    document.body.appendChild(scrim);document.body.appendChild(spot);document.body.appendChild(card);
    scrim.addEventListener("click",end);
  }
  function centerCard(){const M=12;spot.hidden=true;
    card.style.left=Math.max(M,(innerWidth-card.offsetWidth)/2)+"px";
    card.style.top=Math.max(M,(innerHeight-card.offsetHeight)/2)+"px";}
  function rectFor(step){
    const a=document.querySelector(step.target);if(!a)return null;
    const ra=a.getBoundingClientRect();
    if(step.targetEnd){const b=document.querySelector(step.targetEnd);if(b){const rb=b.getBoundingClientRect();
      const top=Math.min(ra.top,rb.top),left=Math.min(ra.left,rb.left),bottom=Math.max(ra.bottom,rb.bottom),right=Math.max(ra.right,rb.right);
      return {top,left,bottom,right,width:right-left,height:bottom-top};}}
    return ra;
  }
  function place(r){
    if(!active||!spot||!card||!r)return;
    const M=12,pad=6;
    spot.hidden=false;
    const sTop=Math.max(M,r.top-pad),sLeft=Math.max(M,r.left-pad);
    const sBottom=Math.min(innerHeight-M,r.bottom+pad),sRight=Math.min(innerWidth-M,r.right+pad);
    spot.style.top=sTop+"px";spot.style.left=sLeft+"px";
    spot.style.width=Math.max(0,sRight-sLeft)+"px";spot.style.height=Math.max(0,sBottom-sTop)+"px";
    const cw=card.offsetWidth,ch=card.offsetHeight;
    let top=sBottom+12; if(top+ch>innerHeight-M)top=sTop-ch-12; if(top<M)top=Math.max(M,innerHeight-ch-M);
    let left=r.left+r.width/2-cw/2; left=Math.max(M,Math.min(left,innerWidth-cw-M));
    card.style.left=left+"px";card.style.top=top+"px";
  }
  function position(step){
    if(step.center||!step.target){centerCard();return;}
    const el=document.querySelector(step.target);
    if(!el){centerCard();return;}
    try{el.scrollIntoView({block:"center",inline:"nearest",behavior:"auto"});}catch(e){}
    requestAnimationFrame(()=>requestAnimationFrame(()=>place(rectFor(step))));
  }
  function paint(){
    const n=TOUR_STEPS.length,step=TOUR_STEPS[idx],last=tourIsLast(idx,n);
    const dots=TOUR_STEPS.map((_,i)=>`<i class="${i===idx?'on':''}"></i>`).join("");
    const startLabel=idx===0?"Start":(last?"Get started":"Next");
    card.innerHTML=`<h3 aria-live="polite">${esc(step.title)}</h3><p>${esc(step.body)}</p>`
      +`<div class="tour-dots" aria-hidden="true">${dots}</div>`
      +`<div class="tour-actions">`
        +(idx>0?`<button class="btn" type="button" data-tour="back">Back</button>`:``)
        +`<button class="btn tour-next" type="button" data-tour="next">${startLabel}</button>`
        +`<button class="tour-skip" type="button" data-tour="skip">Skip</button>`
      +`</div>`;
    if(step.tab&&typeof showTab==="function"&&currentTab()!==step.tab)showTab(step.tab,{silent:true});
    requestAnimationFrame(()=>{position(step);try{card.focus();}catch(e){}});
  }
  function go(i){idx=Math.max(0,Math.min(i,TOUR_STEPS.length-1));paint();}
  function next(){if(tourIsLast(idx,TOUR_STEPS.length)){end();return;}go(tourNext(idx,TOUR_STEPS.length));}
  function back(){go(tourPrev(idx));}
  function trapTab(e){
    if(e.key!=="Tab")return;
    const f=card.querySelectorAll("button");if(!f.length)return;
    const first=f[0],lastEl=f[f.length-1];
    if(e.shiftKey&&document.activeElement===first){e.preventDefault();lastEl.focus();}
    else if(!e.shiftKey&&document.activeElement===lastEl){e.preventDefault();first.focus();}
  }
  function start(trigger){
    if(active)return;
    active=true;idx=0;returnFocus=trigger||document.activeElement;fromTab=typeof currentTab==="function"?currentTab():null;
    ensureEls();
    onKey=function(e){
      if(e.key==="Escape"){e.preventDefault();e.stopPropagation();end();return;}
      if(e.key==="ArrowRight"){e.preventDefault();next();return;}
      if(e.key==="ArrowLeft"){e.preventDefault();back();return;}
      trapTab(e);
    };
    document.addEventListener("keydown",onKey,true);
    onResize=()=>{if(active)position(TOUR_STEPS[idx]);};addEventListener("resize",onResize);
    card.addEventListener("click",e=>{const b=e.target.closest&&e.target.closest("[data-tour]");if(!b)return;
      const a=b.dataset.tour;if(a==="next")next();else if(a==="back")back();else if(a==="skip")end();});
    if(!reduced())requestAnimationFrame(()=>{if(scrim)scrim.classList.add("show");});else scrim.classList.add("show");
    paint();
  }
  function end(){
    if(!active)return;active=false;
    try{localStorage.setItem(TOUR_KEY,tourDoneValue());}catch(_){}
    if(onKey)document.removeEventListener("keydown",onKey,true);onKey=null;
    if(onResize)removeEventListener("resize",onResize);onResize=null;
    scrim.classList.remove("show");
    scrim.remove();spot.remove();card.remove();scrim=spot=card=null;
    if(fromTab&&typeof showTab==="function"&&currentTab()!==fromTab)showTab(fromTab,{silent:true});
    fromTab=null;
    if(returnFocus&&returnFocus.focus){try{returnFocus.focus();}catch(_){}}
    returnFocus=null;
  }
  function maybeAutoStart(){let v=null;try{v=localStorage.getItem(TOUR_KEY);}catch(_){}
    if(!tourShouldAutoStart(v)||active)return;tries=0;
    (function wait(){const busy=["confirmModal","tcsScrim"].some(id=>{const el=document.getElementById(id);return el&&!el.hidden;});
      if(busy){ if(++tries<240) setTimeout(wait,500); return; }
      requestAnimationFrame(()=>start(document.getElementById("btnTour")));})();}
  return {start,end,maybeAutoStart,isActive:()=>active};
})();
