const {JSDOM,VirtualConsole}=require('jsdom');const fs=require('fs');
const html=fs.readFileSync(process.argv[2],'utf8');const errs=[];
const vc=new VirtualConsole();vc.on('jsdomError',e=>errs.push('jsdomError '+e.message));vc.on('error',e=>errs.push('console.error '+e));vc.on('warn',e=>errs.push('warn '+e));
const dom=new JSDOM(html,{runScripts:'dangerously',pretendToBeVisual:true,virtualConsole:vc,url:'https://example.org/'});
const w=dom.window,d=w.document;w.HTMLElement.prototype.scrollIntoView=function(){};
setTimeout(()=>{try{
 const A=(c,m)=>{if(!c)errs.push('ASSERT '+m)};
 A(w.__AECO_READY__,'ready');
 // end auto tour
 const skip=d.querySelector('#tSkip');if(skip)skip.click();
 const D=w.__AECO_DATA__;
 A(d.querySelectorAll('#pgrid .pcard').length===D.personas.length&&D.personas.length>0,'cards '+D.personas.length);A(d.querySelector('#keybar'),'keybar');A(d.querySelectorAll('#pgrid .pcard')[0].querySelectorAll('.rr small').length===8,'stage numbers');A(/^(Leads|Contributes|Advises)/.test(d.querySelector('#pgrid .pcard .rs').textContent),'stage line: '+d.querySelector('#pgrid .pcard .rs').textContent);
 // G-INK: no text inside a button may resolve to a UA system colour (buttontext etc.) — invisible in dark hosts
 const inkScan=()=>d.querySelectorAll('button, button *').forEach(e=>{if(![...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()))return;const c=w.getComputedStyle(e).color;A(!/^(buttontext|canvastext|fieldtext|graytext|)$/i.test(c),'system colour '+c+' on '+e.tagName+'.'+e.className+' "'+e.textContent.trim().slice(0,30)+'"')});
 inkScan();d.querySelector('#pgrid [data-open]').click();inkScan();d.querySelector('#dClose').click();
 // open every persona
 D.personas.forEach(p=>{d.querySelector(`#pgrid [data-open="p:${p.id}"]`).click();A(d.querySelector('#dT').textContent===p.name,'title '+p.id);A(d.querySelectorAll('#dBody .disc').length>=8,'discs '+p.id);
   // drill to works-with and climb
   const ww=d.querySelector('#dBody .xchips [data-open^="p:"]');if(ww){ww.click();A(d.querySelectorAll('#crumbs button').length>=2,'crumb deeper '+p.id);d.dispatchEvent(new w.KeyboardEvent('keydown',{key:'Escape'}));A(d.querySelector('#dT').textContent===p.name,'esc climbs '+p.id)}
   d.querySelector('#dClose').click()});
 const nEco=D.personas.filter(p=>p.group==='ecosystem').length;const eco=d.querySelector('#grp [data-g="ecosystem"]');A(eco&&/Build & Integrate/.test(eco.textContent),'eco chip');eco.click();A(d.querySelectorAll('#pgrid .pcard').length===nEco,'eco filter '+nEco);d.querySelector('#grp [data-g="all"]').click();
 // lifecycle
 d.querySelector('#tab-lifecycle').click();A(!d.querySelector('#v-lifecycle').hidden,'lifecycle shown');
 A(d.querySelectorAll('#xm tbody tr').length===D.personas.length,'rows');A(d.querySelectorAll('#xm tbody td').length===D.personas.length*8,'cells');
 ['nzcic','aia','riba'].forEach(f=>{d.querySelector(`#fw [data-fw="${f}"]`).click();A(d.querySelector('#xm thead th:nth-child(4)').textContent.length>3,'hdr '+f)});
 d.querySelector('#iso').click();A(d.querySelector('#xm tr.iso'),'iso row');
 d.querySelector('#flt [data-k="l"]').click();A(d.querySelectorAll('#xm td.dim').length>0,'filter dims');A(d.querySelector('#flt [data-k="l"]').getAttribute('aria-pressed')==='true'&&d.querySelector('#flt [data-k="all"]').getAttribute('aria-pressed')==='false','filter state');d.querySelector('#flt [data-k="all"]').click();A(d.querySelectorAll('#xm td.dim').length===0,'filter resets');A(d.querySelector('#howto'),'howto visible');A(!d.querySelector('#v-lifecycle .proof-i'),'no tiny info');
 for(let i=0;i<8;i++){d.querySelector(`#xm thead [data-open="s:${i}"]`).click();A(d.querySelector('#dT').textContent.indexOf('RIBA '+i)===0,'stage '+i);d.querySelector('#dClose').click()}
 d.querySelector('#xm tbody td button').click();A(/at RIBA 0/.test(d.querySelector('#dT').textContent),'cell');
 d.querySelector('#dBody [data-open^="s:"]').click();A(d.querySelectorAll('#crumbs button').length===2,'cell->stage deeper');d.querySelector('#dClose').click();
 // revizto
 d.querySelector('#tab-revizto').click();const rows=()=>d.querySelectorAll('#ftab tbody tr.rowbtn').length;A(rows()===D.features.features.length,'all features '+rows());
 const n518=D.features.features.filter(f=>f.new518).length;d.querySelector('#only518').click();A(rows()===n518,n518+' new '+rows());d.querySelector('#only518').click();
 d.querySelector('#appf [data-a="Site"]').click();const site=rows();A(site>0&&site<D.features.features.length,'site filter '+site);d.querySelector('#appf [data-a="all"]').click();
 D.features.features.forEach(f=>{d.querySelector(`#ftab [data-open="f:${f.id}"]`).click();A(d.querySelector('#dT').textContent===f.name,'feat '+f.id);A(d.querySelectorAll('#dBody .appc').length===4,'appgrid '+f.id);d.querySelector('#dClose').click()});
 A(d.querySelectorAll('#nf > div').length===D.features.notFound.length,'notfound');
 // new
 d.querySelector('#tab-new').click();const cards=d.querySelectorAll('#newgrid .ncard');A(cards.length===n518,n518+' cards '+cards.length);
 // search
 const q=d.querySelector('#q');q.value='draft';q.dispatchEvent(new w.Event('input'));A(!d.querySelector('#sres').hidden&&d.querySelectorAll('#sres button').length>0,'search draft');
 q.value='nfc';q.dispatchEvent(new w.Event('input'));A(/NFC/.test(d.querySelector('#sres').textContent),'search nfc shows not-documented');
 const P0=D.personas[D.personas.length-1];q.value=P0.name;q.dispatchEvent(new w.Event('input'));q.dispatchEvent(new w.KeyboardEvent('keydown',{key:'Enter'}));A(d.querySelector('#dT').textContent===P0.name,'search enter opens '+P0.name);
 q.value='zzzqqq';q.dispatchEvent(new w.Event('input'));A(/Nothing matches/.test(d.querySelector('#sres').textContent),'empty search');
 // modals
 d.querySelector('#btnAbout').click();A(!d.querySelector('#mAbout').hidden,'about');d.dispatchEvent(new w.KeyboardEvent('keydown',{key:'Escape'}));A(d.querySelector('#mAbout').hidden,'about esc');
 d.querySelector('#btnGloss').click();A(d.querySelectorAll('#glist > div').length===D.glossary.length,'gloss all');
 const gq=d.querySelector('#gq');gq.value='BEP';gq.dispatchEvent(new w.Event('input'));A(d.querySelectorAll('#glist > div').length>=1,'gloss filter');
 // tour
 d.querySelector('#btnTour').click();
 setTimeout(()=>{A(d.querySelector('.tour-card h3'),'tour step');d.querySelector('#tSkip').click();A(!d.querySelector('.tour-card'),'tour ended');
  // copy fallback
  d.querySelector('#tab-personas').click();d.querySelector('#pgrid [data-open="p:'+D.personas[0].id+'"]').click();d.querySelector('#dBody [data-act="ask"]').click();
  setTimeout(()=>{A(!d.querySelector('#mCopy').hidden||!d.querySelector('#obStatus').hidden,'copy feedback');
   const prompt=d.querySelector('#cpTa').value;A(prompt.indexOf(D.personas[0].name)>=0&&/help\.revizto\.com/.test(prompt)&&prompt.indexOf('I work at '+D.meta.org+' on a project')>=0&&!/I work at Revizto on a project/.test(prompt),'prompt content');A(prompt.indexOf('&lt;')<0||JSON.stringify(D).indexOf('&lt;')>=0,'the copied prompt is plain text, not HTML-escaped');
   const vis=d.body.cloneNode(true);vis.querySelectorAll('style,script').forEach(n=>n.remove());A(vis.textContent.indexOf('Not Documented')>=0&&vis.textContent.indexOf('Questions to ask on your project')>=0,'customer wording present');A(d.querySelector('#trustDate').parentNode.lastElementChild.textContent==='Spot an error? '+D.meta.contact,'corrections line is the configured contact');A(d.querySelector('.fchrome').textContent.indexOf(D.meta.org)>=0,'org in footer');
   const LG='logoAlt' in D.meta,imgs=[...d.querySelectorAll('img')],tl=d.querySelectorAll('header.top img'),fl=d.querySelectorAll('footer.footer img');
   if(LG){A(imgs.length===2&&tl.length===1&&fl.length===1,'the organisation logo once in the masthead and once in the footer, no other image ('+imgs.length+')');if(tl.length===1&&fl.length===1){const s=tl[0].getAttribute('src');A(/^data:image\/(png|jpeg|webp|svg\+xml);base64,[A-Za-z0-9+\/]+=*$/.test(s),'the logo is one embedded image');A(fl[0].getAttribute('src')===s,'the same image in both slots');A(tl[0].className==='logo'&&!!tl[0].closest('.top .brandrow')&&fl[0].className==='fl'&&fl[0]===d.querySelector('footer.footer').firstElementChild,'the logo in the masthead and footer logo slots');A(tl[0].getAttribute('alt')===D.meta.logoAlt&&D.meta.logoAlt.length>0&&fl[0].getAttribute('alt')==='','logo alt text: the organisation in the masthead, empty in the footer');A(!/revizto/i.test(D.meta.logoAlt.split(D.meta.org).join('').replace(/[^A-Za-z]/g,'')),'the logo alt text does not name Revizto');A(d.documentElement.outerHTML.split(s).length===3,'the logo image appears exactly twice')}A(d.querySelectorAll('.orgmark').length===0,'no text mark beside the logo')}
   else{A(imgs.length===0,'no images '+imgs.length);const om=d.querySelectorAll('.orgmark');A(om.length===1&&!!om[0].closest('.top')&&om[0].textContent===D.meta.org,'organisation name in place of the logo, once')}
   A(!('reviztoLogo' in D.meta),'no logo setting in the data');const LS=LG&&tl.length?tl[0].getAttribute('src'):'\u0000';A(!/data:image\/(?!svg\+xml,)/.test(d.documentElement.outerHTML.split(LS).join('')),'no raster or base64 image data outside the logo slots');A(!d.querySelector('link[rel*="icon"]'),'no favicon');A(d.querySelectorAll('svg,picture,source,object,embed,iframe,video,input[type=image]').length===0,'no other image elements');A(d.querySelectorAll('link').length===0,'no link elements '+d.querySelectorAll('link').length);A([...d.querySelectorAll('meta')].every(m=>m.hasAttribute('charset')||m.getAttribute('name')==='viewport'),'only charset and viewport meta');['html','body','header.top','.top .brandrow','.orgmark','footer.footer','.fchrome'].forEach(s=>d.querySelectorAll(s).forEach(e=>{const cs=w.getComputedStyle(e);A(!/url\(|image-set/i.test(cs.backgroundImage+' '+cs.background),'background image on '+s+': '+String(cs.backgroundImage).slice(0,60))}));
   console.log(errs.length?errs.join('\n'):'SMOKE OK');process.exit(errs.length?1:0)},100)},200);
}catch(e){console.log('THROW',e.stack);process.exit(1)}},900);
