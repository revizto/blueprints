/* ===== Revizto AECO Explorer — app ===== read-only; all content from D (data block) */
(function(){
'use strict';
var D=window.__AECO_DATA__;
var VER=D.meta.version, CHECKED=D.meta.checked;
var P=D.personas, ST=D.stages, F=D.features, FW=D.frameworks, G=D.glossary, SRC=D.sources;
var PB={},FB={};P.forEach(function(p){PB[p.id]=p});F.features.forEach(function(f){FB[f.id]=f});
var GROUPS=[['all','All'],['client','Client & Owner'],['design','Design'],['digital','Information & Digital'],['build','Construction'],['operate','Regulate & Operate'],['ecosystem','Build & Integrate']];
var MARK={l:['L','Leads'],c:['C','Contributes'],a:['A','Advises'],n:['·','Not typically involved']};
var APPS=['Desktop','Workspace','Tablet','Site'];
var APPLONG={Desktop:'Desktop app',Workspace:'Revizto Workspace (web)',Tablet:'Tablet apps (Revizto 5 / V5)',Site:'Revizto Site'};
var TABNAME={personas:'Personas',lifecycle:'Lifecycle',revizto:'Revizto',new:"What's new"};
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function $(s,r){return (r||document).querySelector(s)} function $$(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))}
function store(k,v){var K='aecoX.'+(D.meta.slug||'x')+'.'+k;try{if(v===undefined)return localStorage.getItem(K);localStorage.setItem(K,v)}catch(e){return null}}
function fmtDate(iso){var m=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];var p=iso.split('-');return (+p[2])+' '+m[+p[1]-1]+' '+p[0]}
function isUrl(r){return /^https?:\/\//.test(r)}
function srcLink(id){var s=SRC[id];if(!s)return '';return '<a class="src" href="'+esc(s.url)+'" target="_blank" rel="noopener noreferrer">'+esc(s.title)+' →</a>'}
function refLink(r){var t=esc(r.title||r.ref);if(isUrl(r.ref))return '<a class="src" href="'+esc(r.ref)+'" target="_blank" rel="noopener noreferrer">'+t+' →</a>';return t+' <span class="sub2">('+esc(r.ref)+')</span>'}
function stageLabel(n){var fw=state.fw;if(fw==='riba')return 'RIBA '+n+' · '+ST[n].name;var m=FW[fw].map[String(n)];return 'RIBA '+n+' · '+(m&&m!=='—'?'≈ '+(fw==='nzcic'?'NZCIC ':'')+m:'no '+(fw==='nzcic'?'NZCIC':'AIA')+' equivalent')}
/* ---------- state ---------- */
var state={view:store('view')||'personas',fw:store('fw')||D.meta.defaultFw||'riba',iso:store('iso')==='1',only:'all',grp:'all',appf:'all',cat:'all',only518:false};
if(!TABNAME[state.view])state.view='personas'; if(!FW[state.fw])state.fw='riba';
/* ---------- announce: a persistent status line, not a toast ---------- */
function announce(t){$('#obTxt').textContent=t;$('#obStatus').hidden=false}
$('#obDismiss').onclick=function(){$('#obStatus').hidden=true};
/* ---------- tabs ---------- */
function show(v,keepD){state.view=v;store('view',v);$$('.tab').forEach(function(t){var on=t.dataset.v===v;t.setAttribute('aria-selected',on);t.tabIndex=on?0:-1});$$('.view').forEach(function(s){s.hidden=s.id!=='v-'+v});if(!keepD)closeD(true)}
$$('.tab').forEach(function(t){t.onclick=function(){show(t.dataset.v)};t.onkeydown=function(e){var tabs=$$('.tab'),i=tabs.indexOf(t);if(e.key==='ArrowRight'||e.key==='ArrowLeft'||e.key==='Home'||e.key==='End'){e.preventDefault();var n=e.key==='Home'?tabs[0]:e.key==='End'?tabs[tabs.length-1]:tabs[(i+(e.key==='ArrowRight'?1:tabs.length-1))%tabs.length];n.focus();n.click()}}});
$$('[data-jumpv]').forEach(function(b){b.onclick=function(){var v=b.dataset.jumpv;if(v==='grid'){$('#gridCard').scrollIntoView({behavior:'smooth',block:'start'});var f=$('#pgrid .pcard');if(f)f.focus({preventScroll:true})}else show(v)}});
/* ---------- header doors ---------- */
$('#btnMore').onclick=function(){var o=$('#top').classList.toggle('navopen');this.setAttribute('aria-expanded',o)};
/* ---------- personas grid ---------- */
function strip(p){return p.stages.map(function(c,i){return '<span data-tip="RIBA '+i+' · '+esc(ST[i].name)+': '+MARK[c][1]+'"><span class="mk '+c+'" aria-hidden="true">'+MARK[c][0]+'</span><small aria-hidden="true">'+i+'</small></span>'}).join('')}
function ranges(a){var o=[],s=null,p=null;a.forEach(function(n){if(s===null){s=p=n}else if(n===p+1){p=n}else{o.push(s===p?''+s:s+'–'+p);s=p=n}});if(s!==null)o.push(s===p?''+s:s+'–'+p);return o.join(', ')}
function stageLine(p){var parts=[];[['l','Leads at RIBA '],['c','contributes '],['a','advises ']].forEach(function(m){var idx=[];p.stages.forEach(function(c,i){if(c===m[0])idx.push(i)});if(idx.length)parts.push(m[1]+ranges(idx))});var s=parts.join(' · ');if(s&&p.stages.indexOf('l')<0)s=s.charAt(0).toUpperCase()+s.slice(1);return s||'Not typically involved in project stages'}
function stripLabel(p){return 'Involvement by RIBA stage: '+p.stages.map(function(c,i){return i+' '+MARK[c][1].toLowerCase()}).join(', ')}
function renderGrp(){$('#grp').innerHTML=GROUPS.map(function(g){var n=g[0]==='all'?P.length:P.filter(function(p){return p.group===g[0]}).length;return '<button class="chip" type="button" data-g="'+g[0]+'" aria-pressed="'+(state.grp===g[0])+'">'+esc(g[1])+' <span class="n">'+n+'</span></button>'}).join('');$$('#grp .chip').forEach(function(c){c.onclick=function(){state.grp=c.dataset.g;renderGrp();renderGrid()}})}
function renderGrid(){var list=P.filter(function(p){return state.grp==='all'||p.group===state.grp});
 $('#pCount').textContent=P.length+' Personas';
 $('#pgrid').innerHTML=list.map(function(p){var g=GROUPS.filter(function(x){return x[0]===p.group})[0][1];return '<button class="pcard" type="button" data-open="p:'+p.id+'"><span class="g">'+esc(g)+'</span><b>'+esc(p.name)+'</b><span class="w">'+esc(p.oneLine)+'</span><span class="ribbon"><span class="rs">'+esc(stageLine(p))+'</span><span class="rr" role="img" aria-label="'+esc(stripLabel(p))+'">'+strip(p)+'</span></span></button>'}).join('');bindOpen($('#pgrid'))}
/* ---------- drill-down panel: deeper, never resets; Esc climbs one level ---------- */
var trail=[],lastFocus=null,rootView=null;
function bindOpen(root){$$('[data-open]',root).forEach(function(b){b.onclick=function(e){e.preventDefault();var inPanel=!!b.closest('#doss');if(!inPanel){lastFocus=b;trail=[];rootView=state.view}openKey(b.dataset.open,inPanel)}})}
function openKey(key,push){if(!push)trail=[];trail.push(key);renderD()}
function keyTitle(k){var p=k.split(':');if(p[0]==='p')return PB[p[1]].name;if(p[0]==='s')return 'RIBA '+p[1]+' · '+ST[+p[1]].name;if(p[0]==='f')return FB[p[1]].name;if(p[0]==='c')return PB[p[1]].name+' at RIBA '+p[2];return k}
function renderD(){var k=trail[trail.length-1];var p=k.split(':');
 $('#crumbs').innerHTML='<button type="button" data-c="-1">'+esc(TABNAME[rootView||state.view])+'</button>'+trail.slice(0,-1).map(function(t,i){return ' / <button type="button" data-c="'+i+'">'+esc(keyTitle(t))+'</button>'}).join('')+(trail.length>1||true?' / <span aria-current="page">'+esc(keyTitle(k))+'</span>':'');
 $$('#crumbs button').forEach(function(b){b.onclick=function(){var i=+b.dataset.c;if(i<0)closeD();else{trail=trail.slice(0,i+1);renderD()}}});
 $('#dT').textContent=keyTitle(k);
 var html=p[0]==='p'?dPersona(PB[p[1]]):p[0]==='s'?dStage(+p[1]):p[0]==='f'?dFeature(FB[p[1]]):dCell(PB[p[1]],+p[2]);
 $('#dBody').innerHTML=html;
 $$('#dBody .disc>button').forEach(function(x){x.onclick=function(){var d=x.parentNode;d.classList.toggle('open');x.setAttribute('aria-expanded',d.classList.contains('open'))}});
 bindOpen($('#dBody'));
 $$('#dBody [data-act]').forEach(function(b){b.onclick=function(){act(b.dataset.act,b.dataset.id)}});
 var d=$('#doss');d.hidden=false;d.scrollTop=0;var small=window.matchMedia&&window.matchMedia('(max-width:640px)').matches;$('.wrap').inert=!!small;d.setAttribute('aria-modal',small?'true':'false');clearTimeout(closeT);closeT=0;requestAnimationFrame(function(){d.classList.add('open')});$('#scrim').classList.add('on');$('#dT').focus()}
var closeT=0;/* a brief opened within the close animation cancels it: the old close never hides the new brief */
function closeD(silent){var d=$('#doss');if(d.hidden)return;$('.wrap').inert=false;d.classList.remove('open');$('#scrim').classList.remove('on');clearTimeout(closeT);closeT=setTimeout(function(){closeT=0;if(!d.classList.contains('open'))d.hidden=true},200);trail=[];if(!silent&&lastFocus&&document.body.contains(lastFocus))lastFocus.focus()}
function climb(){if(trail.length>1){trail.pop();renderD()}else closeD()}
$('#dClose').onclick=function(){closeD()};$('#scrim').onclick=function(){closeD()};
function disc(t,sum,body,open){return '<div class="disc'+(open?' open':'')+'"><button type="button" aria-expanded="'+!!open+'">'+esc(t)+'<span class="sum">'+esc(sum)+'</span></button><div class="body">'+body+'</div></div>'}
function ul(a){return '<ul>'+a.map(function(x){return '<li>'+esc(x)+'</li>'}).join('')+'</ul>'}
function appChips(f){var h=APPS.filter(function(a){return a in f.apps}).map(function(a){return '<span class="app'+(f.apps[a]?'':' off')+'" title="'+esc(APPLONG[a])+(f.apps[a]?' — available':' — not available')+'">'+a+'</span>'}).join('');return h}
function fitRow(fid,why){var f=FB[fid];if(!f)return '';return '<div class="fit"><button type="button" class="lnkb" data-open="f:'+f.id+'"><b>'+esc(f.name)+'</b></button>'+(f.new518?' <span class="pill new518">5.18</span>':'')+'<div style="color:var(--muted)">'+esc(why)+'</div><div class="meta">'+appChips(f)+(f.licence?'<span class="lic">'+esc(f.licence)+'</span>':'')+(f.src[0]?srcLink(f.src[0]):'')+'</div></div>'}
function dPersona(p){
 var h='<p class="one">'+esc(p.oneLine)+'</p>';
 h+='<div class="kpis"><div class="kpi"><div class="k">Leads at</div><div class="v">'+esc(p.leadsAt)+'</div></div><div class="kpi"><div class="k">Usually employed by</div><div class="v">'+esc(p.employedBy)+'</div></div><div class="kpi"><div class="k">With Revizto</div><div class="v">'+esc(p.withRevizto)+'</div></div></div>';
 if(p.aliases&&p.aliases.length)h+='<p class="sub2">Also called: '+p.aliases.map(function(a){return esc(a.name)+' <span class="tagw">'+esc(a.where)+'</span>'}).join(' ')+'</p>';
 h+=disc('Accountable for',p.accountable.length+' items',ul(p.accountable),true);
 h+=disc('Where Revizto fits',p.reviztoFit.length+' features',p.reviztoFit.map(function(r){return fitRow(r.f,r.why)}).join('')+'<p class="sub2">"With Revizto" above is the Explorer\'s own summary, not a Revizto claim.</p>',true);
 if(p.workflow&&p.workflow.steps)h+=disc('Workflow',p.workflow.name,'<div class="wf"><b>A workflow, not a single feature.</b><ol style="margin:var(--s1) 0 0;padding-left:var(--s4)">'+p.workflow.steps.map(function(s){return '<li>'+esc(s)+'</li>'}).join('')+'</ol></div><div class="xchips">'+(p.workflow.features||[]).filter(function(f){return FB[f]}).map(function(f){return '<button type="button" data-open="f:'+f+'">'+esc(FB[f].name)+'</button>'}).join('')+'</div>');
 if(p.new518&&p.new518.length)h+=disc('New in 5.18 for this role',p.new518.length+' changes',p.new518.map(function(r){return fitRow(r.f,r.why)}).join('')+'<p class="sub2">Which 5.18 changes matter to this role is the Explorer\'s own judgement.</p>');
 h+=disc('Across the lifecycle',stageLine(p),p.stages.map(function(c,i){return '<div class="stg '+c+'"><span class="mk '+c+'" aria-hidden="true">'+MARK[c][0]+'</span><div><div class="t"><button type="button" class="lnkb" data-open="s:'+i+'">'+esc(stageLabel(i))+'</button><span class="lbl">'+MARK[c][1]+'</span></div>'+(p.stageNotes[String(i)]?'<div>'+esc(p.stageNotes[String(i)])+'</div>':'')+'</div></div>'}).join(''));
 h+=disc('What they worry about',p.pressures.length+' pressures',ul(p.pressures));
 h+=disc('What they produce',p.deliverables.length+' deliverables',ul(p.deliverables));
 h+=disc('On your project','Questions to ask and common pitfalls','<div class="lbl">Questions to ask on your project</div>'+ul(p.discovery)+'<div class="lbl" style="margin-top:var(--s3)">Common pitfalls</div>'+ul(p.watchOuts)+(p.house&&p.house.length?'<div class="lbl" style="margin-top:var(--s3)">'+esc(D.meta.houseLabel)+'</div>'+ul(p.house):''));
 if(p.quals&&p.quals.length)h+=disc('Qualifications and bodies',p.quals.length+' listed',p.quals.map(function(q){return '<div class="jur"><span class="tagw">'+esc(q.where)+'</span><b>'+esc(q.name)+'</b>, '+esc(q.body)+(q.url?' <a class="src" href="'+esc(q.url)+'" target="_blank" rel="noopener noreferrer">Source →</a>':'')+'</div>'}).join(''));
 if(p.jurisdiction&&p.jurisdiction.length)h+=disc('Country notes',p.jurisdiction.map(function(j){return j.where}).filter(function(v,i,a){return a.indexOf(v)===i}).join(' · '),p.jurisdiction.map(function(j){return '<div class="jur"><span class="tagw">'+esc(j.where)+'</span>'+esc(j.text)+'</div>'}).join(''));
 var ww=worksWith(p);h+=disc('Works with',ww.length+' personas','<div class="xchips">'+ww.map(function(w){return '<button type="button" data-open="p:'+w+'">'+esc(PB[w].name)+' →</button>'}).join('')+'</div>');
 h+=disc('Sources',p.sources.length+' references','<ul>'+p.sources.map(function(r){return '<li>'+refLink(r)+'</li>'}).join('')+'</ul><p class="sub2">Revizto feature claims are sourced on each feature. Revizto facts checked '+esc(fmtDate(CHECKED))+'.</p>');
 h+='<div class="ask"><button class="btn pri" type="button" data-act="ask" data-id="'+p.id+'">Copy Ask Claude prompt</button><button class="btn" type="button" data-act="brief" data-id="'+p.id+'">Copy brief</button></div>';
 return h}
function worksWith(p){var s=p.worksWith.filter(function(w){return PB[w]});P.forEach(function(o){if(o.id!==p.id&&o.worksWith.indexOf(p.id)>-1&&s.indexOf(o.id)<0)s.push(o.id)});return s}
function whoAt(n,c){return P.filter(function(p){return p.stages[n]===c})}
function chipsP(list){return list.length?'<div class="xchips">'+list.map(function(p){return '<button type="button" data-open="p:'+p.id+'">'+esc(p.name)+'</button>'}).join('')+'</div>':'<p class="sub2">None.</p>'}
function dStage(n){var s=ST[n];
 var h='<p class="one">'+esc(s.purpose)+'</p>';
 h+='<div class="kpis"><div class="kpi"><div class="k">RIBA 2020</div><div class="v">'+n+' '+esc(s.name)+'</div></div><div class="kpi"><div class="k">≈ NZCIC</div><div class="v">'+esc(FW.nzcic.map[String(n)])+'</div></div><div class="kpi"><div class="k">≈ AIA</div><div class="v">'+esc(FW.aia.map[String(n)])+'</div></div></div>';
 h+=disc('Who leads and contributes',whoAt(n,'l').length+' lead · '+whoAt(n,'c').length+' contribute','<div class="lbl">Leads</div>'+chipsP(whoAt(n,'l'))+'<div class="lbl" style="margin-top:var(--s3)">Contributes</div>'+chipsP(whoAt(n,'c'))+'<div class="lbl" style="margin-top:var(--s3)">Advises</div>'+chipsP(whoAt(n,'a')),true);
 h+=disc('Core tasks','RIBA wording',ul(s.coreTasks)+'<p class="sub2">RIBA\'s own task wording is UK-based (for example, Building Regulations). Country specifics are under Country notes.</p>',true);
 h+=disc('Outputs',s.outputs.length+' outputs',ul(s.outputs));
 h+=disc('Information management (ISO 19650)',(s.info.deliverables||[]).join(' · '),ul(s.info.activities)+'<div class="xchips" style="margin-top:var(--s2)">'+(s.info.deliverables||[]).map(function(d){return '<span class="tagw">'+esc(d)+'</span>'}).join('')+'</div>');
 if(s.revizto&&s.revizto.length)h+=disc('Where Revizto fits at this stage',s.revizto.length+' features',s.revizto.map(function(r){return fitRow(r.f,r.why)}).join(''));
 else h+=disc('Where Revizto fits at this stage','Little at this stage','<p>Revizto is rarely used at this stage: there are no models to coordinate yet.</p>');
 h+=disc('Risks',s.risks.length+' risks',ul(s.risks));
 if(s.jurisdiction&&s.jurisdiction.length)h+=disc('Country notes',s.jurisdiction.map(function(j){return j.where}).filter(function(v,i,a){return a.indexOf(v)===i}).join(' · '),s.jurisdiction.map(function(j){return '<div class="jur"><span class="tagw">'+esc(j.where)+'</span>'+esc(j.text)+'</div>'}).join(''));
 h+=disc('Sources',s.sources.length+' references','<ul>'+s.sources.map(function(r){return '<li>'+refLink(r)+'</li>'}).join('')+'</ul><p class="sub2">'+esc(FW._note)+'</p>');
 return h}
function dFeature(f){
 var h='<p class="one">'+esc(f.desc)+'</p>';
 h+='<div>'+(f.new518?'<span class="pill new518">New in 5.18</span> ':'')+(f.since?'<span class="pill ed">Since '+esc(f.since)+'</span> ':'')+(f.licence?'<span class="lic">'+esc(f.licence)+'</span>':'')+'</div>';
 h+='<div class="appgrid">'+APPS.map(function(a){var v=f.apps[a];var cls=v===1?'y':v===0?'x':'u';var t=v===1?'Available':v===0?'Not available':'Not stated';return '<div class="appc '+cls+'"><div class="k">'+esc(APPLONG[a])+'</div><div class="v">'+t+'</div></div>'}).join('')+'</div>';
 if(f.note)h+='<p class="sub2"><b>Note:</b> '+esc(f.note)+'</p>';
 if(f.licence)h+='<div class="notice caution"><b><span class="ico ico-warn" aria-hidden="true"></span>Licence tiers.</b> '+esc(F._meta.licenceNote)+'</div>';
 var users=[];P.forEach(function(p){(p.reviztoFit.concat(p.new518||[])).forEach(function(r){if(r.f===f.id)users.push([p,r.why])})});
 h+=disc('Who uses it, and why',users.length+' personas',users.length?users.map(function(u){return '<div class="fit"><button type="button" class="lnkb" data-open="p:'+u[0].id+'"><b>'+esc(u[0].name)+'</b></button><div style="color:var(--muted)">'+esc(u[1])+'</div></div>'}).join(''):'<p class="sub2">No persona brief cites this feature yet.</p>',true);
 var stg=ST.filter(function(s){return (s.revizto||[]).some(function(r){return r.f===f.id})});
 if(stg.length)h+=disc('Stages where it matters',stg.length+' stages','<div class="xchips">'+stg.map(function(s){return '<button type="button" data-open="s:'+s.n+'">RIBA '+s.n+' · '+esc(s.name)+'</button>'}).join('')+'</div>');
 h+=disc('Revizto sources','Checked '+fmtDate(CHECKED),'<ul>'+f.src.map(function(id){return '<li>'+srcLink(id)+'</li>'}).join('')+'</ul>',true);
 return h}
function dCell(p,n){var c=p.stages[n];
 var h='<p class="one"><span class="mk '+c+'" aria-hidden="true">'+MARK[c][0]+'</span> '+esc(MARK[c][1])+' at '+esc(stageLabel(n))+'.</p>';
 h+=p.stageNotes[String(n)]?'<p>'+esc(p.stageNotes[String(n)])+'</p>':'<p class="sub2">Not typically involved at this stage on a traditional route.</p>';
 h+='<div class="ask"><button class="btn" type="button" data-open="p:'+p.id+'">Open the '+esc(p.name)+' brief</button><button class="btn" type="button" data-open="s:'+n+'">Open RIBA '+n+' · '+esc(ST[n].name)+'</button></div>';
 return h}
/* ---------- copy actions ---------- */
function briefMd(p){var L=['# '+p.name,'',p.oneLine,'','- Leads at: '+p.leadsAt,'- Usually employed by: '+p.employedBy,'','## Accountable for'].concat(p.accountable.map(function(x){return '- '+x}),['','## Where Revizto fits'],p.reviztoFit.map(function(r){var f=FB[r.f];return '- '+f.name+': '+r.why+(f.src[0]&&SRC[f.src[0]]?' ('+SRC[f.src[0]].url+')':'')}),['','## Across the lifecycle (RIBA 2020)'],p.stages.map(function(c,i){return '- RIBA '+i+' '+ST[i].name+': '+MARK[c][1]+(p.stageNotes[String(i)]?' — '+p.stageNotes[String(i)]:'')}),['','## Questions to ask on your project'],p.discovery.map(function(x){return '- '+x}),['','## Common pitfalls'],p.watchOuts.map(function(x){return '- '+x}),(p.house&&p.house.length?['','## '+D.meta.houseLabel].concat(p.house.map(function(x){return '- '+x})):[]),['','Source: '+D.meta.org+' AECO Explorer '+VER+', Revizto facts checked '+fmtDate(CHECKED)+'.']);return L.join('\n')}
function askPrompt(p){return 'I work at '+D.meta.org+' on a project with a '+p.name+' ('+p.oneLine+').\n\nContext from our AECO Explorer (Revizto facts checked '+fmtDate(CHECKED)+'):\n\n'+briefMd(p)+'\n\nHelp me work well with this role: what they are accountable for at our current stage, which questions to ask, and where Revizto helps them or does not. If the Revizto Project Intelligence Blueprint is open, relate this to the live project data. Only use Revizto capabilities listed above or documented on help.revizto.com, and say when you are unsure.'}
function copy(text,what){function fb(){$('#cpTa').value=text;openModal('mCopy');setTimeout(function(){$('#cpTa').select()},30)}
 try{if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(text).then(function(){announce(what+' copied to the clipboard.')},fb)}else fb()}catch(e){fb()}}
function act(a,id){var p=PB[id];if(a==='ask')copy(askPrompt(p),'Ask Claude prompt for '+p.name);if(a==='brief')copy(briefMd(p),'Brief for '+p.name)}
/* ---------- lifecycle matrix ---------- */
function renderMx(){var iso=state.iso;
 var h='<caption class="sr-only">Persona involvement by stage</caption><thead><tr><th scope="col" style="text-align:left;position:sticky;left:0;z-index:2">Persona</th>'+ST.map(function(s,i){var lab=state.fw==='riba'?s.name:(FW[state.fw].map[String(i)]||'—');return '<th scope="col"><button type="button" data-open="s:'+i+'"><span class="sn">RIBA '+i+(state.fw==='riba'?'':' · '+s.name)+'</span>'+(state.fw!=='riba'&&lab!=='—'?'≈ ':'')+esc(lab)+'</button></th>'}).join('')+'</tr>';
 if(iso)h+='<tr class="iso"><th scope="row" style="text-align:left;position:sticky;left:0">ISO 19650 information</th>'+ST.map(function(s,i){return '<td style="background:var(--teal-wash);font-size:var(--fs-1);color:var(--teal-ink);padding:var(--s2)">'+esc(FW.iso.map[String(i)]||'')+'</td>'}).join('')+'</tr>';
 h+='</thead><tbody>'+P.map(function(p){return '<tr><th scope="row"><button type="button" data-open="p:'+p.id+'">'+esc(p.name)+'</button></th>'+p.stages.map(function(c,i){var dim=(c!=='n'&&state.only!=='all'&&c!==state.only)?' class="dim"':'';return '<td'+dim+'><button type="button"'+(dim?' tabindex="-1"':'')+' aria-label="'+esc(p.name+', RIBA stage '+i+' '+ST[i].name+': '+MARK[c][1])+'" data-open="c:'+p.id+':'+i+'"><span class="mk '+c+'" aria-hidden="true">'+MARK[c][0]+'</span></button></td>'}).join('')+'</tr>'}).join('')+'</tbody>';
 $('#xm').innerHTML=h;bindOpen($('#xm'));
 $('#mapnote').innerHTML=esc(state.fw==='riba'?FW.riba.note:FW[state.fw].note)+' <a class="src" href="'+esc(FW[state.fw].url)+'" target="_blank" rel="noopener noreferrer">'+esc(FW[state.fw].name)+' →</a>'+(iso?' · ISO 19650: '+esc(FW.iso.note||'')+' <a class="src" href="'+esc(FW.iso.url)+'" target="_blank" rel="noopener noreferrer">ISO →</a>':'');
 $$('#fw button').forEach(function(x){x.setAttribute('aria-pressed',x.dataset.fw===state.fw)});$('#iso').checked=iso}
$$('#fw button').forEach(function(b){b.onclick=function(){state.fw=b.dataset.fw;store('fw',state.fw);renderMx();if(trail.length)renderD()}});
$('#iso').onchange=function(){state.iso=this.checked;store('iso',state.iso?'1':'0');renderMx()};
$$('#flt .fchip').forEach(function(b){b.onclick=function(){state.only=b.dataset.k;$$('#flt .fchip').forEach(function(x){x.setAttribute('aria-pressed',x===b)});renderMx()}});
/* ---------- Revizto truth table ---------- */
function renderCats(){$('#catf').innerHTML=[['all','All categories']].concat(F.cats).map(function(c){var n=c[0]==='all'?F.features.length:F.features.filter(function(f){return f.cat===c[0]}).length;return '<button class="chip" type="button" data-c="'+c[0]+'" aria-pressed="'+(state.cat===c[0])+'">'+esc(c[1])+' <span class="n">'+n+'</span></button>'}).join('');$$('#catf .chip').forEach(function(b){b.onclick=function(){state.cat=b.dataset.c;renderCats();renderF()}})}
function renderF(){var rows=F.features.filter(function(f){return (!state.only518||f.new518)&&(state.appf==='all'||f.apps[state.appf]===1)&&(state.cat==='all'||f.cat===state.cat)});
 rows.sort(function(a,b){return (b.new518?1:0)-(a.new518?1:0)});
 $('#ftab').innerHTML='<caption class="sr-only">Revizto features</caption><thead><tr><th scope="col">Feature (Revizto\'s name)</th><th scope="col">What it does</th><th scope="col">Where it works</th><th scope="col">Since</th><th scope="col">Source</th></tr></thead><tbody>'+(rows.length?rows.map(function(f){var stated=APPS.some(function(a){return a in f.apps});return '<tr class="rowbtn"><td class="nm"><button type="button" class="lnkb" data-open="f:'+f.id+'"><b>'+esc(f.name)+'</b></button>'+(f.new518?'<span class="pill new518">New in 5.18</span>':'')+(f.licence?'<div><span class="lic">'+esc(f.licence)+'</span></div>':'')+'</td><td>'+esc(f.desc)+'</td><td>'+(stated?appChips(f):'<span class="vf">Not stated</span>')+(f.note?'<div class="vf" style="white-space:normal">'+esc(f.note)+'</div>':'')+'</td><td class="vf">'+esc(f.since||'—')+'</td><td>'+srcLink(f.src[0])+'<div class="vf">Checked '+esc(fmtDate(CHECKED))+'</div></td></tr>'}).join(''):'<tr><td colspan="5" style="color:var(--muted)">No feature matches these filters. Clear a filter to see more.</td></tr>')+'</tbody>';
 var hid=state.appf==='all'?0:F.features.filter(function(f){return (!state.only518||f.new518)&&(state.cat==='all'||f.cat===state.cat)&&!(state.appf in f.apps)}).length;
 $('#fhid').textContent=hid?hid+' more feature'+(hid>1?'s':'')+' match, but Revizto doesn\'t state whether '+(hid>1?'they work':'it works')+' in this app. Choose All to see '+(hid>1?'them':'it')+'.':'';
 bindOpen($('#ftab'));$$('#ftab tr.rowbtn').forEach(function(tr){tr.onclick=function(e){if(e.target.closest('a,button'))return;var b=$('[data-open]',tr);if(b)b.click()}})}
$$('#appf button').forEach(function(b){b.onclick=function(){state.appf=b.dataset.a;$$('#appf button').forEach(function(x){x.setAttribute('aria-pressed',x===b)});renderF()}});
$('#only518').onchange=function(){state.only518=this.checked;renderF()};
function renderNF(){$('#nf').innerHTML=F.notFound.map(function(n){return '<div><b><span class="ico ico-warn" aria-hidden="true"></span>'+esc(n.claim)+'</b>'+esc(n.say)+(n.src&&n.src[0]?'<div style="margin-top:var(--s1)">'+srcLink(n.src[0])+'</div>':'')+'</div>'}).join('');$('#licNote').innerHTML='<b><span class="ico ico-warn" aria-hidden="true"></span>About licence tiers.</b> '+esc(F._meta.licenceNote)+' '+srcLink('w-pricing')}
/* ---------- what's new ---------- */
function renderNew(){$('#newgrid').innerHTML=F.features.filter(function(f){return f.new518}).map(function(f){var who=[];P.forEach(function(p){(p.new518||[]).forEach(function(r){if(r.f===f.id)who.push([p,r.why])})});var stated=APPS.some(function(a){return a in f.apps});
 return '<div class="ncard"><span class="pill new518" style="align-self:flex-start">5.18</span><h3><button type="button" class="lnkb" data-open="f:'+f.id+'" style="color:var(--ink);text-decoration:none">'+esc(f.name)+'</button></h3><p>'+esc(f.desc)+'</p><div class="gap"><b>Where:</b> '+(stated?APPS.filter(function(a){return a in f.apps}).map(function(a){return esc(APPLONG[a])+(f.apps[a]?'':' (not available)')}).join(' · '):'Not stated by Revizto')+(f.note?'. '+esc(f.note):'')+'</div><div class="lbl">Who it matters to, and why ('+who.length+')</div><div class="ppl">'+who.map(function(w){return '<div><button type="button" class="lnkb" data-open="p:'+w[0].id+'">'+esc(w[0].name)+'</button>: '+esc(w[1])+'</div>'}).join('')+'</div><div>'+srcLink(f.src[0])+'</div></div>'}).join('');bindOpen($('#newgrid'))}
/* ---------- search: one box, every kind of thing ---------- */
var SIDX=[];
P.forEach(function(p){SIDX.push({k:'p:'+p.id,t:p.name,s:p.oneLine,g:'Personas',x:[p.name,p.oneLine,(p.aliases||[]).map(function(a){return a.name}).join(' '),p.accountable.join(' ')].join(' ')})});
ST.forEach(function(s){SIDX.push({k:'s:'+s.n,t:'RIBA '+s.n+' · '+s.name,s:s.purpose,g:'Stages',x:[s.name,'stage '+s.n,s.purpose,FW.nzcic.map[String(s.n)],FW.aia.map[String(s.n)]].join(' ')})});
F.features.forEach(function(f){SIDX.push({k:'f:'+f.id,t:f.name,s:f.desc,g:'Revizto features',x:[f.name,f.desc,f.note||''].join(' ')})});
F.notFound.forEach(function(n){SIDX.push({k:'nf',t:n.claim,s:'Not documented by Revizto: '+n.say,g:'Not Revizto features',x:n.claim+' '+n.say})});
G.forEach(function(g){SIDX.push({k:'g:'+g.term,t:g.term,s:g.def,g:'Glossary',x:g.term+' '+g.def})});
var sSel=-1,sHits=[];
function search(q){q=q.trim().toLowerCase();var box=$('#sres');if(!q){box.hidden=true;$('#q').setAttribute('aria-expanded','false');$('#q').removeAttribute('aria-activedescendant');return}
 var words=q.split(/\s+/);sHits=SIDX.map(function(e){var t=e.t.toLowerCase(),x=e.x.toLowerCase();if(!words.every(function(w){return x.indexOf(w)>-1||t.indexOf(w)>-1}))return null;var sc=(t.indexOf(q)===0?0:t.indexOf(q)>-1?1:2);return [sc,e]}).filter(Boolean).sort(function(a,b){return a[0]-b[0]}).slice(0,14).map(function(a){return a[1]});var GO=['Personas','Stages','Revizto features','Not Revizto features','Glossary'];sHits.sort(function(a,b){return GO.indexOf(a.g)-GO.indexOf(b.g)});
 var html='',last='',open=false;sHits.forEach(function(e,i){if(e.g!==last){if(open)html+='</div>';html+='<div role="group" aria-label="'+esc(e.g)+'"><div class="sh" role="presentation">'+esc(e.g)+'</div>';open=true;last=e.g}html+='<button type="button" role="option" id="sopt'+i+'" data-i="'+i+'" aria-selected="'+(i===sSel)+'"'+(i===sSel?' class="on"':'')+'>'+esc(e.t)+'<span>'+esc(e.s.length>110?e.s.slice(0,108)+'…':e.s)+'</span></button>'});if(open)html+='</div>';
 box.innerHTML=html||'<div class="none">Nothing matches "'+esc(q)+'". Try a role, a stage name or a Revizto feature.</div>';box.hidden=false;$('#q').setAttribute('aria-expanded','true');if(sSel>-1){$('#q').setAttribute('aria-activedescendant','sopt'+sSel);var o=$('#sopt'+sSel);if(o&&o.scrollIntoView)o.scrollIntoView({block:'nearest'})}else $('#q').removeAttribute('aria-activedescendant');
 $$('#sres button').forEach(function(b){b.onclick=function(){pick(+b.dataset.i)}})}
function pick(i){var e=sHits[i];if(!e)return;$('#sres').hidden=true;lastFocus=$('#q');
 if(e.k==='nf'){show('revizto');$('#nf').scrollIntoView({behavior:'smooth'});return}
 if(e.k.indexOf('g:')===0){openGloss(e.t);return}
 rootView=state.view;trail=[];openKey(e.k,false)}
$('#q').oninput=function(){sSel=-1;search(this.value)};
$('#q').onkeydown=function(e){if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();if(!sHits.length)return;sSel=(sSel+(e.key==='ArrowDown'?1:sHits.length-1))%sHits.length;search(this.value)}else if(e.key==='Enter'){e.preventDefault();pick(sSel<0?0:sSel)}else if(e.key==='Escape'){if(this.value||!$('#sres').hidden){e.stopPropagation();e.preventDefault();this.value='';search('')}}};
document.addEventListener('click',function(e){if(!e.target.closest('.xsearchwrap'))$('#sres').hidden=true});
/* ---------- modals ---------- */
var modalReturn=null;
function openModal(id){modalReturn=document.activeElement;var m=$('#'+id);m.hidden=false;var f=$('input,button,textarea',m);if(f)f.focus()}
function closeModal(m){m.hidden=true;if(modalReturn&&document.body.contains(modalReturn))modalReturn.focus()}
$$('.modal').forEach(function(m){m.onclick=function(e){if(e.target===m)closeModal(m)};$$('[data-close]',m).forEach(function(b){b.onclick=function(){closeModal(m)}});
 m.addEventListener('keydown',function(e){if(e.key!=='Tab')return;var f=$$('a[href],button,input,textarea',m).filter(function(x){return !x.disabled&&x.offsetParent!==null});if(!f.length)return;if(e.shiftKey&&document.activeElement===f[0]){e.preventDefault();f[f.length-1].focus()}else if(!e.shiftKey&&document.activeElement===f[f.length-1]){e.preventDefault();f[0].focus()}})});
var gcat='all';
function renderGloss(){var q=($('#gq').value||'').toLowerCase();var cats=[['all','All'],['industry','Industry'],['information','Information'],['contract','Contract'],['regulatory','Regulatory'],['revizto','Revizto']];
 $('#gcat').innerHTML=cats.map(function(c){return '<button class="chip" type="button" data-c="'+c[0]+'" aria-pressed="'+(gcat===c[0])+'">'+c[1]+'</button>'}).join('');$$('#gcat .chip').forEach(function(b){b.onclick=function(){gcat=b.dataset.c;renderGloss()}});
 var list=G.filter(function(g){return (gcat==='all'||g.cat===gcat)&&(!q||(g.term+' '+g.def).toLowerCase().indexOf(q)>-1)}).sort(function(a,b){return a.term.localeCompare(b.term)});
 $('#glist').innerHTML=list.length?list.map(function(g){return '<div id="g-'+esc(g.term.replace(/[^A-Za-z0-9]/g,'_'))+'"><b>'+esc(g.term)+'</b> <span class="tagw">'+esc(g.where)+'</span><p>'+esc(g.def)+'</p>'+(g.src?(isUrl(g.src)?'<a class="src" href="'+esc(g.src)+'" target="_blank" rel="noopener noreferrer">Source →</a>':'<span class="sub2">Source: '+esc(g.src)+'</span>'):'')+'</div>'}).join(''):'<p class="sub2">No term matches.</p>'}
function openGloss(term){gcat='all';$('#gq').value=term||'';renderGloss();openModal('mGloss');if(term)$('#gq').select()}
$('#gq').oninput=renderGloss;$('#btnGloss').onclick=function(){openGloss('')};
$('#btnAbout').onclick=function(){var nsk={};P.concat(ST).forEach(function(x){(x.sources||[]).forEach(function(r){nsk[r.ref]=1})});
 $('#mAboutBody').innerHTML='<h2 class="confirm-h" id="mAboutH">About the AECO Explorer</h2><p class="confirm-sum">A read-only map of the AECO industry for '+esc(D.meta.org)+': who the people are, when in a project they matter, and where Revizto fits. Built with the Revizto AECO Explorer skill.</p>'+
 '<div class="notice"><b>Version '+esc(VER)+'.</b> Revizto facts checked '+esc(fmtDate(CHECKED))+' against Revizto 5.18 (13 Oct 2026). '+P.length+' personas, '+ST.length+' stages, '+F.features.length+' Revizto features, '+G.length+' glossary terms.</div>'+
 '<h3 style="font-size:var(--fs-3)">How the content is kept trustworthy</h3><ul style="padding-left:var(--s4)"><li>Every Revizto claim comes from Revizto-authored pages: the Help Centre, revizto.com, Revizto press releases and Revizto\'s App Store listing, and links to it.</li><li>"Available" and "Not available" for an app are only shown when a Revizto source says so; otherwise it says "Not stated".</li><li>Workflows are labelled as workflows, not features.</li><li>There are no named people, quotes, testimonials, salaries or unsourced statistics.</li><li>Country-specific content is tagged NZ, UK, AU or US. The default stage model is RIBA Plan of Work 2020, and mappings to NZCIC and AIA are approximate.</li><li>The persona-to-5.18 mapping and the "With Revizto" summaries are the Explorer\'s own judgement, labelled as such.</li></ul>'+
 '<h3 style="font-size:var(--fs-3)">Licence tiers</h3><p>'+esc(F._meta.licenceNote)+'</p>'+
 '<h3 style="font-size:var(--fs-3)">Revizto sources ('+Object.keys(SRC).length+')</h3><ul style="padding-left:var(--s4)">'+Object.keys(SRC).sort().map(function(k){return '<li>'+srcLink(k)+'</li>'}).join('')+'</ul>'+
 '<p class="sub2">Industry content draws on '+Object.keys(nsk).length+' public references, cited on each persona and stage.'+(D.meta.custom?' '+esc(D.meta.custom):'')+'</p>';openModal('mAbout')};
/* ---------- tour: Blueprint classes, auto-starts once ---------- */
var TOUR=[['#tabrow .tabs','Four views','Personas, the project lifecycle, Revizto\'s feature truth table, and what changed in 5.18.'],['.xsearchwrap','Find anything','Type a role, a stage, a Revizto feature or a term. Press / to jump here from anywhere.'],['#gridCard','Open a persona','Each brief answers first, then lets you expand: accountabilities, where Revizto fits, the lifecycle, questions to ask and sources.'],['.trust','Check the source','Every Revizto claim links to the Revizto page it came from. If it isn\'t sourced, it isn\'t here.']];
var ti=-1,tEls=null,tT=0,tAuto=0;/* the tour's timers are owned, so a dismissed tour never repaints or restarts */
function tourStep(i){ti=i;if(!tEls){tEls={sc:document.createElement('div'),sp:document.createElement('div'),cd:document.createElement('div')};tEls.sc.className='tour-scrim';tEls.sp.className='tour-spot';tEls.cd.className='tour-card';tEls.cd.setAttribute('role','dialog');tEls.cd.setAttribute('aria-modal','true');tEls.cd.setAttribute('aria-labelledby','tourH');tEls.cd.tabIndex=-1;document.body.appendChild(tEls.sc);document.body.appendChild(tEls.sp);document.body.appendChild(tEls.cd);tEls.sc.onclick=endTour;requestAnimationFrame(function(){if(tEls)tEls.sc.classList.add('show')})}
 show('personas');var s=TOUR[i],el=$(s[0]);if(el)el.scrollIntoView({block:'center'});
 clearTimeout(tT);tT=setTimeout(function(){tT=0;if(!tEls||ti!==i)return;var r=el?el.getBoundingClientRect():{top:80,left:24,width:200,height:60};tEls.sp.style.top=(r.top-6)+'px';tEls.sp.style.left=(r.left-6)+'px';tEls.sp.style.width=(r.width+12)+'px';tEls.sp.style.height=(r.height+12)+'px';tEls.sp.hidden=false;
  tEls.cd.innerHTML='<h3 id="tourH">'+esc(s[1])+'</h3><p>'+esc(s[2])+'</p><div class="tour-dots">'+TOUR.map(function(_,j){return '<i class="'+(j===i?'on':'')+'"></i>'}).join('')+'</div><div class="tour-actions">'+(i>0?'<button class="btn" type="button" id="tBack">Back</button>':'')+'<button class="btn pri" type="button" id="tNext">'+(i<TOUR.length-1?'Next':'Done')+'</button><button class="tour-skip" type="button" id="tSkip">Skip tour</button></div>';
  var below=r.top+r.height+16,cardH=200;var top=(below+cardH<window.innerHeight)?below:Math.max(16,r.top-cardH-16);tEls.cd.style.top=top+'px';tEls.cd.style.left=Math.max(12,Math.min(r.left,window.innerWidth-372))+'px';
  $('#tNext').onclick=function(){if(ti<TOUR.length-1)tourStep(ti+1);else endTour()};if($('#tBack'))$('#tBack').onclick=function(){tourStep(ti-1)};$('#tSkip').onclick=endTour;$('#tNext').focus()},60)}
function endTour(){clearTimeout(tT);tT=0;clearTimeout(tAuto);tAuto=0;if(!tEls)return;['sc','sp','cd'].forEach(function(k){tEls[k].remove()});tEls=null;ti=-1;store('toured','1');$('#btnTour').focus()}
$('#btnTour').onclick=function(){clearTimeout(tAuto);tAuto=0;tourStep(0)};
/* ---------- keyboard: / to search, Esc climbs one level ---------- */
document.addEventListener('keydown',function(e){var tag=(document.activeElement||{}).tagName;
 if(e.key==='/'&&tag!=='INPUT'&&tag!=='TEXTAREA'){e.preventDefault();$('#q').focus();return}
 if(e.key==='Escape'){if(e.defaultPrevented&&e.target&&e.target.id==='q')return;if(tEls){endTour();return}var m=$$('.modal').filter(function(x){return !x.hidden})[0];if(m){closeModal(m);return}if(!$('#sres').hidden){$('#sres').hidden=true;return}if(trail.length)climb()}});
/* ---------- boot ---------- */
$('#verBadge').textContent='Checked '+fmtDate(CHECKED)+' · Revizto 5.18';$('#trustDate').textContent='Revizto facts last checked: '+fmtDate(CHECKED);
$('#fpills').innerHTML='<span class="fpill">Version <b>'+esc(VER)+'</b></span><span class="fpill">Release <b>5.18</b></span><span class="fpill">Checked <b>'+esc(fmtDate(CHECKED))+'</b></span><span class="fpill">Personas <b>'+P.length+'</b></span><span class="fpill">Frameworks <b>RIBA · NZCIC · AIA · ISO 19650</b></span>';
renderGrp();renderGrid();renderMx();renderCats();renderF();renderNF();renderNew();show(state.view,true);
if(!store('toured')&&window.innerWidth>640)tAuto=setTimeout(function(){tAuto=0;if(!tEls&&!store('toured'))tourStep(0)},500);
window.__AECO_READY__=true;
})();
