'use strict';
const GAME='Phasmophobia (Manual)';
const $=s=>document.querySelector(s);
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const attr=esc;
const fragment=new URLSearchParams(location.hash.slice(1));
const query=new URLSearchParams(location.search||'');
const requestedPanel=query.get('panel');
const desktopMode=query.get('desktop')==='1';
let nativePanels=[],nativeBusy=false;
const panelRole=['journal','truck','activity'].includes(requestedPanel)?requestedPanel:'';
const panelWindows={};
const panelNames={journal:'Journal',truck:'Truck inventory',activity:'Activity log'};
let remainingAnchor=null, remainingFingerprint='',dragging=null,layoutSaving=false,widthSaveQueue=Promise.resolve(),widthSaveGeneration=0;
const token=fragment.get('token') || sessionStorage.getItem('journalToken');
if(fragment.has('token')){sessionStorage.setItem('journalToken',token);history.replaceState(null,'',location.pathname+(location.search||''));}
let state=null, previous='', page='connection', selectedMap='', filters={maps:'all',ghosts:'all',cursed:'all'}, searches={ghosts:'',cursed:''}, busy=false, toastTimer, options=null, documentYaml=null, yamlText='', pollRunning=false;
const titles={journal:'Journal',shop:'Shop',yaml:'YAML Editor',settings:'Settings',connection:'Connection'};
const DEFAULT_PREFERENCES={confirm_checks:true,confirm_shop_purchases:true,show_activity_log:true,show_truck_inventory:true,hide_starter_equipment:false,dark_mode:false,truck_share:215,journal_share:555,activity_share:230,truck_icon_size:72,activity_black:false,activity_font_size:15};
let chatSending=false;
let preferences={...DEFAULT_PREFERENCES},settingsSaving=false,truckFingerprint='',iconSizing=false;
function isDetached(role){return desktopMode?nativePanels.includes(role):!!panelWindows[role]&&!panelWindows[role].closed;}
// A single viewport-sized grid. Shares are saved independently of screen size.
const LAYOUT_DEFAULTS={truck_share:215,journal_share:555,activity_share:230};
const MIN_PANEL_WIDTH={truck:150,journal:340,activity:155};
let panelGeometry=null;
function computeGeometry(total,roles,prefs){
  const minima={},widths={};
  const minimum=roles.reduce((n,r)=>n+MIN_PANEL_WIDTH[r],0);
  const scale=Math.min(1,total/minimum);
  roles.forEach(r=>minima[r]=MIN_PANEL_WIDTH[r]*scale);
  let remaining=total,active=[...roles];
  while(active.length){
    const weight=active.reduce((n,r)=>n+prefs[r+'_share'],0);
    const fixed=active.filter(r=>remaining*prefs[r+'_share']/weight<minima[r]-0.0001);
    if(!fixed.length){active.forEach(r=>widths[r]=remaining*prefs[r+'_share']/weight);break;}
    fixed.forEach(r=>{widths[r]=minima[r];remaining-=widths[r];});
    active=active.filter(r=>!fixed.includes(r));
  }
  return {roles,widths,minima,total};
}
function resizeLayout(){
  const workspace=$('#workspace');
  const roles=[];
  if(!workspace.classList.contains('hide-truck'))roles.push('truck');
  roles.push('journal');
  if(!workspace.classList.contains('hide-activity'))roles.push('activity');
  const style=typeof getComputedStyle==='function'?getComputedStyle(workspace):{paddingLeft:'20px',paddingRight:'20px',columnGap:'16px'};
  const width=workspace.clientWidth||window.innerWidth||1600;
  const total=Math.max(1,width-(parseFloat(style.paddingLeft)||0)-(parseFloat(style.paddingRight)||0)-(parseFloat(style.columnGap)||0)*(roles.length-1));
  panelGeometry=computeGeometry(total,roles,preferences);
  // Fractional tracks consume precisely the available width, including rounding.
  roles.forEach(r=>workspace.style.setProperty('--'+r+'-track',Math.max(.001,panelGeometry.widths[r])+'fr'));
  workspace.style.setProperty('--truck-icon-size',preferences.truck_icon_size+'px');
  document.querySelectorAll('[data-resize]').forEach(el=>el.setAttribute('aria-valuenow',String(Math.round(panelGeometry.widths[el.dataset.resize]||0))));
  positionRemaining();
}
function adjustedShares(geometry,prefs,side,delta){
  const {roles,widths,minima,total}=geometry;
  const left=side==='truck'?'truck':'journal',right=side==='truck'?'journal':'activity';
  if(!roles.includes(left)||!roles.includes(right))return {};
  const change=Math.max(minima[left]-widths[left],Math.min(widths[right]-minima[right],delta));
  if(Math.abs(change)<.01)return {};
  const next={...widths,[left]:widths[left]+change,[right]:widths[right]-change};
  // Preserve hidden panel shares; visible shares sum to their original total.
  const pool=roles.reduce((n,r)=>n+prefs[r+'_share'],0),result={};
  let used=0;
  roles.forEach((r,i)=>{
    const share=i===roles.length-1?pool-used:Math.max(1,Math.min(pool-used-(roles.length-i-1),Math.round(next[r]/total*pool)));
    result[r+'_share']=share;used+=share;
  });
  return result;
}
function resizeDivider(side,delta,geometry=panelGeometry,original=preferences){
  const next=adjustedShares(geometry,original,side,delta);
  if(!Object.keys(next).length)return false;
  Object.assign(preferences,next);resizeLayout();return true;
}
function applyPreferences(){
  const truckVisible=panelRole==='truck'||(!panelRole&&preferences.show_truck_inventory&&!isDetached('truck'));
  const activityVisible=panelRole==='activity'||(!panelRole&&preferences.show_activity_log&&!isDetached('activity'));
  $('#workspace').classList.toggle('hide-truck',!truckVisible);
  $('#workspace').classList.toggle('hide-activity',!activityVisible);
  $('#truck-inventory').hidden=!truckVisible;
  $('#activity-dock').hidden=!activityVisible;
  document.body.classList.toggle('dark-mode',preferences.dark_mode);
  $('#activity-dock').classList.toggle('black-log',preferences.activity_black);
  $('#activity-dock').style.setProperty('--activity-font-size',preferences.activity_font_size+'px');
  if(remainingAnchor?.closest?.('[hidden]'))closeRemaining();
  resizeLayout();renderTruck();renderRemaining();
}
function updateDetached(){
  if(panelRole)return;
  const controls=$('#detached-controls'),active=desktopMode?nativePanels:Object.keys(panelWindows).filter(isDetached);
  controls.hidden=!active.length;
  controls.innerHTML=active.map(role=>'<span>'+esc(panelNames[role])+' popped out '+button('Focus','focus:'+role,'subtle')+button('Dock back','dock:'+role,'secondary')+'</span>').join('');
  applyPreferences();
}
function desktopApi(){const bridge=window.pywebview?.api;if(!bridge)throw Error('Desktop window is still starting. Try again.');return bridge;}
function updateNativePanels(roles){
  if(!Array.isArray(roles))return;
  const next=Object.keys(panelNames).filter(r=>roles.includes(r));
  if(next.join(',')===nativePanels.join(','))return;
  const wasJournal=isDetached('journal');nativePanels=next;
  updateDetached();if(page==='journal'&&wasJournal!==isDetached('journal'))render();
}
async function nativePanelAction(action,role){
  if(nativeBusy)return;
  nativeBusy=true;
  try{const roles=await desktopApi()[action](role);updateNativePanels(roles);}
  catch(e){toast(e.message||'Could not manage desktop window.',true);}
  finally{nativeBusy=false;}
}
function focusPanel(role){
  if(desktopMode){nativePanelAction('focus_panel',role);return;}
  panelWindows[role]?.focus();
}
function openPanel(role){
  if(panelRole||!panelNames[role])return;
  if(isDetached(role)){focusPanel(role);return;}
  if(desktopMode){closeRemaining();nativePanelAction('open_panel',role);return;}
  const dims={journal:[960,850],truck:[440,690],activity:[440,790]}[role];
  // Same origin and session token: all windows address exactly one Python session.
  const url='/?panel='+role+'#token='+encodeURIComponent(token||'');
  const popup=window.open(url,'phasmo-'+role,'popup=yes,width='+dims[0]+',height='+dims[1]+',resizable=yes,scrollbars=yes');
  if(!popup){toast('Allow pop-ups for this local Journal, then try again.',true);return;}
  panelWindows[role]=popup;
  closeRemaining();updateDetached();if(role==='journal'&&page==='journal')render();
}
function dockPanel(role){
  if(desktopMode){nativePanelAction('dock_panel',role);return;}
  const popup=panelWindows[role];if(popup&&!popup.closed)popup.close();
  delete panelWindows[role];updateDetached();if(role==='journal'&&page==='journal')render();
}
async function checkWindows(){
  if(panelRole)return;
  if(desktopMode){if(!nativeBusy&&window.pywebview?.api){try{updateNativePanels(await desktopApi().panels());}catch{}}return;}
  const closed=Object.keys(panelWindows).filter(role=>!isDetached(role));
  if(closed.length){closed.forEach(role=>delete panelWindows[role]);updateDetached();if(closed.includes('journal')&&page==='journal')render();}
}
function setupPanel(){
  if(!panelRole)return;
  document.body.classList.toggle('popup',true);
  document.body.classList.toggle('popup-'+panelRole,true);
  $('#popup-heading').hidden=false;$('#popup-title').textContent=panelNames[panelRole];
  $('#main-content').hidden=panelRole!=='journal';
  document.title=panelNames[panelRole]+' · Phasmopelago Journal';
}
async function persistWidth(){
  layoutSaving=true;
  const generation=++widthSaveGeneration,data=Object.fromEntries(Object.keys(LAYOUT_DEFAULTS).map(k=>[k,preferences[k]]));
  const task=widthSaveQueue.then(()=>api('preferences',data));
  widthSaveQueue=task.catch(()=>{});
  try{await task;}
  catch(e){toast(e.message,true);}
  finally{if(generation===widthSaveGeneration)layoutSaving=false;}
}
async function loadPreferences(){
  try{const result=await api('preferences');preferences={...DEFAULT_PREFERENCES,...result.preferences};}
  catch(err){toast('Could not load local settings; safe defaults used.',true);}
  applyPreferences();
}
function confirmAction(message,title='Confirm action',accept='Confirm'){
  const dialog=$('#confirmation');
  $('#confirm-title').textContent=title;
  $('#confirm-message').textContent=message;
  $('#confirm-accept').textContent=accept;
  dialog.returnValue='';
  return new Promise(resolve=>{
    dialog.addEventListener('close',()=>resolve(dialog.returnValue==='ok'),{once:true});
    dialog.showModal();
  });
}
async function checkConfirmation(message,kind){
  if(!preferences[kind])return true;
  return confirmAction(message,kind==='confirm_checks'?'Complete check':'Confirm purchase',kind==='confirm_checks'?'Complete':'Purchase');
}

const sectionIds=new Set(['overview','investigations','discoveries']);
let initialLoad=true, connectionWasReady=false, activityFingerprint='',activityFilter='all';
function updateNav(){
  document.querySelectorAll('.nav').forEach(b=>{
    const current=b.dataset.page===(['connection','shop'].includes(page)?'journal':page);
    b.classList.toggle('active',current);
    if(current)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');
  });
}
async function api(path,payload){
  const response=await fetch('/api/'+path,{method:payload===undefined?'GET':'POST',headers:{'X-Journal-Token':token||'','Content-Type':'application/json'},body:payload===undefined?undefined:JSON.stringify(payload)});
  const data=await response.json();
  if(!response.ok)throw Error(data.error||'Request failed');
  return data;
}
function toast(message,error=false){
  const node=$('#toast');node.textContent=message;node.className='visible'+(error?' error':'');clearTimeout(toastTimer);
  toastTimer=setTimeout(()=>node.className='',4000);
}
function setPage(next){
  if(!titles[next])return;
  if(panelRole && panelRole!=='journal')return;
  if(panelRole==='journal')next='journal';
  if(next==='journal' && !state?.ready&&!panelRole)next='connection';
  page=next;
  updateNav();
  if(page==='yaml'){renderYaml();}else render();
  window.scrollTo(0,0);
}
function affordableShopCount(){return state?.shop?.filter(e=>e.status==='Buy').length||0;}
function shopShortcut(text,kind='secondary'){
  const n=affordableShopCount();
  return '<button class="'+kind+' shop-shortcut" data-action="open-shop" title="'+n+' listings available to purchase">'+esc(text)+' <span class="nav-count">'+n+'</span></button>';
}
async function openShop(){
  if(!panelRole){setPage('shop');return;}
  try{
    if(desktopMode){await desktopApi().open_shop();return;}
    if(window.opener&&!window.opener.closed){window.opener.setPage('shop');window.opener.focus();return;}
    throw Error('Open the shop from the main Journal window.');
  }catch(err){toast(err.message,true);}
}
function jump(section){
  if(!sectionIds.has(section))return;
  if(page!=='journal')setPage('journal');
  const target=document.getElementById(section);
  if(target)target.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});
}
function pageHead(title,desc,extra=''){return '<div class="page-head"><div><h1>'+esc(title)+'</h1>'+(desc?'<p>'+esc(desc)+'</p>':'')+'</div>'+extra+'</div>';}
function badge(label,kind=''){return '<span class="pill '+kind+'">'+esc(label)+'</span>';}
function button(text,action,kind='primary',other=''){return '<button class="'+kind+'" data-action="'+attr(action)+'" '+other+'>'+esc(text)+'</button>';}
function meter(n,t){return '<div class="meter"><span style="width:'+Math.min(100,Math.max(0,t?100*n/t:0))+'%"></span></div>';}
function noRoom(){
  return '<div class="empty"><h2>Your journal is ready.</h2><p>Connect to an Archipelago room to begin.</p><div class="button-row" style="justify-content:center">'+button('Connect to a room','nav:connection')+'</div></div>';
}
function count(rows){return rows.filter(r=>r.checked).length;}
function available(rows){return rows.filter(r=>r.can_submit&&!r.checked&&!r.pending).length;}
function mapRows(name){return state.checks.filter(r=>r.map===name);}
const mapImages={
  '6 Tanglewood Drive':0,'42 Edgefield Road':1,'10 Ridgeview Court':2,"Nell's Diner":3,
  'Grafton Farmhouse':4,'13 Willow Street':5,'Point Hope':6,'Camp Woodwind':7,
  'Brownstone High School':8,'Bleasdale Farmhouse':9,'Sunny Meadows':10,'Prison':11,
  'Maple Lodge Campsite':12,'Point Hope Restricted':13,'Prison Restricted':14,
  'Brownstone High School Restricted':15,'Sunny Meadows Restricted':10
};
function mapThumbnail(name,cls='map-symbol'){
  const i=mapImages[name];
  return Number.isInteger(i)?'<span class="'+cls+' map-art" aria-hidden="true" style="--map-x:'+(i%4)*100/3+'%;--map-y:'+Math.floor(i/4)*100/3+'%"></span>':'<span class="'+cls+'" aria-hidden="true">⌂</span>';
}
function mapTile(m){
  const rows=mapRows(m.name),n=count(rows),availableN=available(rows),logicReady=rows.some(r=>r.accessible&&!r.checked&&!r.pending);
  return '<button class="map-tile '+(!m.unlocked?'locked ':logicReady?'available ':'')+(selectedMap===m.name&&page==='journal'?'selected':'')+'" data-map="'+attr(m.name)+'" aria-pressed="'+(selectedMap===m.name)+'">'+mapThumbnail(m.name)+'<span class="map-meta"><b>'+esc(m.name)+'</b><small>'+(!m.unlocked?'Map locked':availableN+' available')+'</small>'+meter(n,rows.length)+'</span><span class="map-count">'+n+'/'+rows.length+'</span></button>';
}
function updateChatControls(){
  const disabled=!state?.ready||state.mode!=='live'||chatSending;
  $('#activity-message').disabled=disabled;$('#activity-send').disabled=disabled;
}
function renderActivity(){
  if(!state)return;
  updateChatControls();
  const status=state.mode==='demo'?'Simulated room':state.ready?'Live room':state.status;
  $('#activity-status').textContent=status;
  document.querySelectorAll('[data-activity]').forEach(b=>{
    const active=b.dataset.activity===activityFilter;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active));
  });
  const entries=(state.activity||[]).filter(e=>activityFilter==='all'||e.mine!==false).slice().reverse();
  const fingerprint=JSON.stringify([activityFilter,entries]);
  if(fingerprint===activityFingerprint)return;
  activityFingerprint=fingerprint;
  const body=$('#activity-body');
  const previousTop=body.scrollTop, previousHeight=body.scrollHeight||0;
  const atBottom=previousHeight-previousTop-(body.clientHeight||0)<35||!body.innerHTML;
  const first=body.querySelector?.('.activity-row');
  const oldFirst=first?.textContent;
  body.innerHTML=entries.length?entries.map(e=>'<div class="activity-row '+attr(e.kind)+'"><span class="dot"></span><span>'+activityText(e)+'</span></div>').join(''):'<div class="activity-row">No matching activity yet.</div>';
  if(atBottom||!oldFirst)body.scrollTop=body.scrollHeight||0;
  else body.scrollTop=previousTop;

}
function activityText(e){
  const text=String(e.text||''),name=e.item_name,cls=e.item_color;
  if(!name||!['progression','useful','filler','trap','coin','soul'].includes(cls))return esc(text);
  const i=text.indexOf(name);if(i<0)return esc(text);
  return esc(text.slice(0,i))+'<span class="item-color item-'+cls+'">'+esc(name)+'</span>'+esc(text.slice(i+name.length));
}
function stat(icon,label,value,detail,cls=''){return '<div class="stat '+cls+'"><div class="stat-label"><span>'+icon+'</span>'+esc(label)+'</div><strong>'+esc(value)+'</strong><small>'+esc(detail)+'</small></div>';}
function sectionHead(title,action,label='View all'){return '<div class="section-head"><h2>'+esc(title)+'</h2>'+(action?button(label,action,'link'):'')+'</div>';}
function journal(){
  if(!state.ready)return panelRole?'<div class="empty">Connect to a room from the main Journal window.</div>':connection();
  if(!panelRole&&isDetached('journal'))return '<div class="empty detached-journal"><h2>Journal is popped out</h2>'+button('Focus Journal','focus:journal','secondary')+button('Dock back','dock:journal')+'</div>';
  const g=state.goal,mapN=state.maps.filter(m=>m.unlocked).length,done=count(state.checks),total=state.checks.length,soul=g.kind==='souls';
  const goalText=soul?'Collect '+g.target+' Souls':g.description;
  const heading=pageHead('Investigation Journal',state.mode==='demo'?'Practice room · Simulated rewards':state.name+' · Archipelago','<div class="button-row">'+badge(state.mode==='demo'?'Demo mode':'Live room',state.mode==='demo'?'gold':'')+(!panelRole?button('Pop out ↗','pop:journal','subtle'):'')+'</div>');
  const hero='<section class="hero" id="overview"><div><div class="eyebrow">Victory objective</div><h2>'+esc(goalText)+'</h2><p>'+esc(soul?'Find Souls through investigations, the shop, and other players.':'Complete '+(g.perfect?'Perfect Investigations ':'winning investigations ')+'on '+state.victory_difficulty+'.')+'</p>'+(g.sent?badge('Victory submitted'):g.met?button('Submit victory','goal'):'')+'</div><div class="hero-stats"><div class="big-number">'+g.progress+' <small>/ '+g.target+'</small></div>'+meter(g.progress,g.target)+'<div class="meter-label"><span>'+esc(soul?'Souls collected':'Map trophies collected')+'</span><span>'+Math.round(g.target?100*Math.min(g.progress,g.target)/g.target:0)+'%</span></div></div></section>';
  const stats='<div class="stats journal-stats">'+stat('⌂','Maps unlocked',mapN+' / '+state.maps.length,'Investigation locations')+stat('✓','Checks complete',done+' / '+total,available(state.checks)+' available')+'</div>';
  const jumpLinks='<nav class="section-nav" aria-label="Journal sections">'+[['investigations','Investigations'],['discoveries','Ghosts & cursed objects']].map(([id,label])=>button(label,'jump:'+id,'subtle')).join('')+shopShortcut('Shop')+'</nav>';
  const remaining=!preferences.show_truck_inventory?'<div class="button-row remaining-shortcut">'+button('Remaining Equipment','remaining','secondary','aria-controls="remaining-panel" aria-expanded="false"')+'</div>':'';
  return heading+hero+stats+remaining+jumpLinks+
    '<section class="journal-section" id="investigations">'+maps()+'</section>'+
    '<section class="journal-section" id="discoveries"><div class="section-head section-title"><h2>Discoveries</h2></div><div class="discoveries-grid">'+collections('Ghost Discoveries','Ghost discoveries','Identify each ghost.','ghosts')+collections('Cursed Objects','Cursed objects','Use each cursed possession.','cursed')+'</div></section>';
}
function checkRow(r){
  const done=r.checked,pending=r.pending,locked=!r.can_submit&&!done&&!pending;
  let sub=done?'Completed':pending?'Waiting for server receipt':locked?r.reason:!r.accessible?'Only submit after completing all 3 objectives':'Ready to check';
  return '<div class="check-row '+(done?'done':pending?'pending':locked?'locked':'')+'"><button class="check-box" data-check="'+r.id+'" aria-label="'+attr('Complete '+r.title)+'" '+(done||pending||locked?'disabled':'')+'>'+(done?'✓':pending?'…':locked?'⊘':'')+'</button><div class="check-info"><b>'+esc(r.title)+'</b><small>'+esc(sub)+'</small></div></div>';
}
function selectedRows(rows,section){
  const filter=filters[section],search=searches[section]||'';
  return rows.filter(r=>(filter==='all'||filter==='available'&&r.can_submit&&!r.checked&&!r.pending||filter==='remaining'&&!r.checked||filter==='done'&&r.checked)&&(!search||r.title.toLowerCase().includes(search.toLowerCase())));
}
function toolbar(section,withSearch=false){
 return '<div class="toolbar">'+[['all','All'],['available','Available'],['remaining','Remaining'],['done','Completed']].map(([k,v])=>'<button class="filter '+(filters[section]===k?'active':'')+'" data-filter="'+k+'" data-section="'+section+'" aria-pressed="'+(filters[section]===k)+'">'+v+'</button>').join('')+(withSearch?'<input id="search-'+section+'" data-search="'+section+'" class="search" placeholder="Search…" value="'+attr(searches[section]||'')+'" aria-label="Search '+section+'">':'')+'</div>';
}
function maps(){
  if(!state.maps.length)return '<div class="empty">No maps enabled.</div>';
  if(!state.maps.some(m=>m.name===selectedMap))selectedMap=(state.maps.find(m=>m.unlocked)||state.maps[0]).name;
  const m=state.maps.find(m=>m.name===selectedMap),rows=mapRows(m.name);
  const contract=state.goal.kind==='maps'?rows.find(r=>r.categories.includes('Victory Contracts')):null;
  const filtered=selectedRows(rows.filter(r=>!r.categories.includes('Victory Contracts')),'maps'),groups={};
  filtered.forEach(r=>{let c=r.categories[0];(groups[c]??=[]).push(r);});
  const win=contract?'<section class="victory-check"><div class="victory-check-label">Map Win · '+esc(state.victory_difficulty)+'</div>'+checkRow(contract)+(state.goal.perfect?'<p>Complete the Perfect Investigation on the same contract.</p>':'')+'</section>':'';
  const detail='<div class="panel map-check-panel"><div class="map-detail-heading '+(!m.unlocked?'locked':'')+'"><div class="map-detail-name">'+mapThumbnail(m.name,'map-detail-thumb')+'<div><h3>'+esc(m.name)+'</h3><p>'+count(rows)+' of '+rows.length+' checks complete · '+available(rows)+' available</p></div></div>'+badge(m.unlocked?'Map unlocked':'Map locked',m.unlocked?'':'red')+(!m.unlocked?hintButton('Map Access - '+m.name):'')+'</div>'+win+'<div class="map-toolbar">'+toolbar('maps')+'</div>'+(filtered.length?Object.entries(groups).map(([c,list])=>'<section class="check-section"><h4>'+esc(c)+'</h4>'+list.map(checkRow).join('')+'</section>').join(''):'<div class="panel-pad note">No checks match this filter.</div>')+'</div>';

  return '<div class="section-head section-title"><h2>Investigations</h2>'+badge(state.maps.filter(m=>m.unlocked).length+' / '+state.maps.length+' maps')+'</div><div class="map-layout"><div class="map-list" aria-label="Choose map">'+state.maps.map(mapTile).join('')+'</div><div class="map-detail">'+detail+'</div></div>';
}
function collections(category,title,desc,section){
  const rows=state.checks.filter(r=>r.categories.includes(category)),list=selectedRows(rows,section);
  return '<section class="panel discovery-panel" id="collection-'+section+'"><div class="discovery-header"><div class="section-head"><h3>'+esc(title)+'</h3>'+badge(count(rows)+' / '+rows.length+' complete')+'</div><p>'+esc(desc)+'</p>'+toolbar(section,true)+'</div><div class="discovery-list" data-list="'+section+'">'+(list.length?list.map(checkRow).join(''):'<div class="panel-pad note">No matching checks are enabled or available.</div>')+'</div></section>';
}
function refreshCollection(section){
  const element=document.querySelector('[data-list="'+section+'"]');
  if(!element)return;
  const category=section==='ghosts'?'Ghost Discoveries':'Cursed Objects';
  const list=selectedRows(state.checks.filter(r=>r.categories.includes(category)),section);
  element.innerHTML=list.length?list.map(checkRow).join(''):'<div class="panel-pad note">No matching checks are enabled or available.</div>';
}
const equipmentArt=['EMF Reader','Spirit Box','UV Light','Thermometer','Video Camera','D.O.T.S. Projector','Ghost Writing Book','Flashlight','Photo Camera','Sound Recorder','Motion Sensor','Sound Sensor','Parabolic Microphone','Crucifix','Salt','Tripod','Head Gear','Firelight','Igniter','Incense','Sanity Medication','Dowsing Rods','Soul','Phasmocoin'];
const revisedEquipmentArt={'Sound Sensor':2,'Sanity Medication':3};
const alpha6EquipmentArt={'Thermometer':'thermometer','Motion Sensor':'motion-sensor','D.O.T.S. Projector':'dots-projector','Spirit Box':'spirit-box','Igniter':'igniter'};
function art(name,fallback='▣',cls='gear-icon'){
  if(name==='Phasmocoin')return '<span class="'+cls+' phasmocoin-art" aria-hidden="true"></span>';
  if(Object.hasOwn(alpha6EquipmentArt,name))return '<span class="'+cls+' equipment-art alpha6-art art-'+alpha6EquipmentArt[name]+'" aria-hidden="true"></span>';
  if(Object.hasOwn(revisedEquipmentArt,name)){
    const index=revisedEquipmentArt[name];
    return '<span class="'+cls+' equipment-art revised-art" aria-hidden="true" style="--sprite-x:'+(index%2)*100+'%;--sprite-y:'+Math.floor(index/2)*100+'%"></span>';
  }
  const index=equipmentArt.indexOf(name);
  return index<0?'<span class="'+cls+'" aria-hidden="true">'+fallback+'</span>':
    '<span class="'+cls+' equipment-art" aria-hidden="true" style="--sprite-x:'+(index%6)*20+'%;--sprite-y:'+Math.floor(index/6)*100/3+'%"></span>';
}
function renderTruck(){
  if(!state)return;
  const owned=state.ready?state.gear.filter(g=>g.unlocked):[];
  const gear=owned.filter(g=>!preferences.hide_starter_equipment||g.randomized);
  const summary=$('#truck-summary'), cargo=$('#truck-cargo'),hint=$('#truck-hint-summary');
  hint.hidden=!state.ready||state.hint?.cost==null;
  hint.textContent=hintText();
  const values=state.ready?[state.coin.balance,state.souls,state.goal.kind,state.difficulty,owned.length,preferences.hide_starter_equipment,gear.map(g=>g.name),state.maps.filter(m=>m.unlocked).length,state.maps.length,affordableShopCount()]:null;
  const fingerprint=JSON.stringify(values);
  if(fingerprint===truckFingerprint)return;
  truckFingerprint=fingerprint;
  if(!state.ready){summary.textContent='Waiting for connection';cargo.innerHTML='<span class="truck-empty">Connect to load equipment</span>';return;}
  summary.innerHTML='<div class="truck-resources '+(state.goal.kind==='souls'?'':'one-resource')+'"><div class="truck-coins">'+art('Phasmocoin','◈','truck-resource-icon')+'<span><b>'+state.coin.balance+'</b><small>Phasmocoin</small></span>'+shopShortcut('Open Shop')+'</div>'+(state.goal.kind==='souls'?'<div>'+art('Soul','✦','truck-resource-icon')+'<span><b>'+state.souls+'</b><small>Souls</small></span></div>':'')+'</div><div class="truck-difficulty"><span>Difficulty</span><strong>'+esc(state.difficulty)+'</strong></div><div class="truck-count">'+owned.length+' / '+state.gear.length+' equipment · '+state.maps.filter(m=>m.unlocked).length+' / '+state.maps.length+' maps</div>';
  cargo.innerHTML=gear.length?'<div class="truck-grid">'+gear.map(g=>'<span class="truck-item" role="img" aria-label="'+attr(g.name)+'" title="'+attr(g.name)+'">'+art(g.name,'▣','truck-icon')+'</span>').join('')+'</div>':'<span class="truck-empty">'+(preferences.hide_starter_equipment?'No randomized equipment unlocked':'No equipment unlocked')+'</span>';
}
function hintText(){
  const h=state?.hint;
  if(!h||h.cost==null)return '';
  return h.cost===0?'Free hints · host setting':h.points!=null?h.points+' hint points · host cost '+h.cost+'%':'Hint costs set by host';
}
function hintButton(item){
  const can=state?.hint?.items?.includes(item);
  return can?'<button class="hint-btn" data-hint="'+attr(item)+'" title="'+attr('Request hint for '+cleanItem(item))+'">Hint</button>':'';
}
const DIFFICULTY_LEVELS=['Amateur','Intermediate','Professional','Nightmare','Insanity'];
function remainingMarkup(){
  if(!state?.ready)return '<p class="note">Connect to load remaining equipment.</p>';
  const locked=state.gear.filter(g=>!g.unlocked);
  const difficulty=state.progressive?DIFFICULTY_LEVELS.slice(Math.max(1,state.difficulty_count+1)):[];
  const card=(image,name,item)=>'<div class="remaining-item" title="'+attr(name)+'">'+image+'<b>'+esc(name)+'</b>'+hintButton(item)+'</div>';
  return (locked.length?'<div class="remaining-grid">'+locked.map(g=>card(art(g.name,'▣','remaining-icon'),g.name,'Equipment Unlock - '+g.name)).join('')+'</div>':'<p class="note">All equipment unlocked.</p>')+
    (difficulty.length?'<h3>Locked difficulties</h3><div class="remaining-grid">'+difficulty.map(d=>card('<span class="remaining-icon difficulty-icon">☠︎</span>',d,'Progressive Difficulty')).join('')+'</div>':'');
}
function positionRemaining(){
  if(!remainingAnchor||$('#remaining-panel').hidden)return;
  if(remainingAnchor.closest?.('[hidden]')){closeRemaining();return;}
  if(remainingAnchor.isConnected===false){
    closeRemaining();return;
  }
  const rect=remainingAnchor.getBoundingClientRect();
  const panel=$('#remaining-panel'),vw=window.innerWidth,vh=window.innerHeight;
  const width=Math.min(330,vw-18),height=Math.min(panel.scrollHeight||490,vh-20);
  const left=rect.right+width+12<=vw?rect.right+8:rect.left-width-8>=8?rect.left-width-8:Math.max(8,Math.min(rect.left,vw-width-8));
  panel.style.width=width+'px';panel.style.left=left+'px';
  panel.style.top=Math.max(8,Math.min(rect.top-140,vh-height-8))+'px';
}
function renderRemaining(){
  if(!remainingAnchor)return;
  const markup=remainingMarkup();
  if(markup!==remainingFingerprint){$('#remaining-content').innerHTML=markup;remainingFingerprint=markup;}
  positionRemaining();
}
function closeRemaining(){
  if(remainingAnchor)remainingAnchor.setAttribute('aria-expanded','false');
  remainingAnchor=null;$('#remaining-panel').hidden=true;
}
function toggleRemaining(anchor){
  if(remainingAnchor===anchor&&!$('#remaining-panel').hidden){closeRemaining();return;}
  closeRemaining();remainingAnchor=anchor;anchor.setAttribute('aria-expanded','true');
  $('#remaining-panel').hidden=false;renderRemaining();
}
function cleanItem(n){return (n||'Unknown item').replace(/^Equipment Unlock - /,'').replace(/^Map Access - /,'');}
function shopIcon(e,label){
  if(e.remote)return '<span class="offer-icon archipelago-icon"><img src="/art/archipelago.webp" alt="Archipelago"></span>';
  if(e.item==='Progressive Difficulty')return '<span class="offer-icon difficulty-icon" aria-label="Difficulty">☠︎</span>';
  if(e.item.startsWith('Map Access - '))return mapThumbnail(label,'offer-icon');
  return art(label,e.item==='Soul'?'✦':'▣','offer-icon');
}
function offerType(e){
  if(e.remote)return 'Multiworld';
  if(e.item==='Soul')return 'Soul';
  if(e.item==='Progressive Difficulty')return 'Difficulty';
  if(e.item.startsWith('Map Access - '))return 'Location';
  if(e.item.startsWith('Equipment Unlock - '))return 'Equipment';
  return 'Item';
}
function shop(){
  const back=button('Go back to Journal','nav:journal','secondary');
  if(!state?.maps.length)return pageHead('Phasmocoin shop','',back)+noRoom();
  const w=state.coin;
  const wallet='<div class="shop-wallet"><div><div class="eyebrow" style="color:var(--gold)">Available balance</div><div class="big-number">'+art('Phasmocoin','◈','shop-coin wallet-coin')+' '+w.balance+'</div></div><div class="wallet-detail"><div><b>'+w.total+'</b><small>Received</small></div><div><b>'+w.spent+'</b><small>Spent / reserved</small></div></div></div>';
  return pageHead('Phasmocoin shop','','<div class="button-row">'+(state.shop_enabled?'':badge('Disabled','muted'))+back+'</div>')+wallet+(state.shop.length?'<div class="shop-grid">'+state.shop.map(e=>{
    const label=cleanItem(e.item);
    return '<article class="offer '+(e.remote?'remote ':'')+(['Purchased','Released'].includes(e.status)?'purchased':'')+'"><div class="offer-top">'+shopIcon(e,label)+''+badge(offerType(e),e.remote?'muted':'')+'</div><h3>'+esc(label)+'</h3>'+(e.remote?'<p>Recipient: '+esc(e.recipient_name)+'</p>':'')+'<div class="offer-bottom"><span class="price">'+art('Phasmocoin','◈','shop-coin price-coin')+' '+e.price+'</span><button class="buy-btn" data-buy="'+e.id+'" '+(e.status==='Buy'?'':'disabled')+'>'+esc(e.status==='Buy'?'Purchase':e.status)+'</button></div></article>';
  }).join('')+'</div>':'<div class="empty"><h2>No listings available</h2><p>Stock depends on the generated seed and shop settings.</p></div>');
}
function connection(){
  const ready=state.ready;
  const address=state.mode==='live'?state.room.replace(/^wss:\/\/archipelago\.gg:(\d+)$/, '$1'):'';
  return '<div class="connection-screen"><div class="connection-intro"><img class="connection-emblem" src="/art/phasmopelago.webp" alt="Phasmopelago"><h1>'+esc(ready?'Manage connection':'Begin investigation')+'</h1><p>'+esc(ready?'Your journal is connected to '+state.name+'.':'Connect to your room to open the investigation journal.')+'</p></div><div class="connection-grid"><section class="panel form-panel"><h2>Archipelago room</h2><form id="connect-form"><div class="form-field"><label for="room">Server port</label><input id="room" name="room" autocomplete="off" placeholder="12345" aria-describedby="room-help" required value="'+attr(address)+'"><small id="room-help" class="setting-hint">archipelago.gg — enter just the room port, or a full custom server address.</small></div><div class="form-field"><label for="slot">Player / slot name</label><input id="slot" name="slot" autocomplete="off" required placeholder="PhasmoPlayer" value="'+attr(state.mode==='live'?state.name:'')+'"></div><div class="form-field"><label for="password">Room password (optional)</label><input id="password" name="password" type="password" autocomplete="off"></div><div class="button-row"><button id="connect-button" class="primary" type="submit">'+(ready?'Reconnect':'Connect')+'</button>'+(ready?button('Disconnect','disconnect','subtle')+button('Return to journal','nav:journal','subtle'):'')+'</div></form><p id="connection-message" role="status" class="connection-message">'+esc(state.status)+'</p></section></div></div>';
}
const PREFERENCE_ROWS={
  confirm_checks:['Confirm checklist submissions','Ask before sending a completed check. When disabled, clicking a check submits it immediately.'],
  confirm_shop_purchases:['Confirm shop purchases','Ask before spending Phasmocoin. Disable for one-click purchases.'],
  show_activity_log:['Show activity log','Keep the live activity panel visible in the right margin.'],
  show_truck_inventory:['Show truck inventory','Keep your coins, Souls, unlocked difficulty and equipment visible in the left margin.'],
  hide_starter_equipment:['Hide starter equipment','Hide non-randomized starter equipment in the truck. Randomized equipment you unlock stays visible.'],
  activity_black:['Black activity log','Use a black console-style background with bright event colors.'],
  dark_mode:['Dark mode','Darken the parchment while keeping the original textures and artwork.']
};
function preferenceRow(key){
  const [label,description]=PREFERENCE_ROWS[key];
  return '<label class="preference-row" for="pref-'+key+'"><span><b>'+esc(label)+'</b><small>'+esc(description)+'</small></span><input type="checkbox" id="pref-'+key+'" data-preference="'+key+'" role="switch" '+(preferences[key]?'checked':'')+' '+(settingsSaving?'disabled':'')+'></label>';
}
function settingsPage(){
  return pageHead('Settings','Local preferences — these do not change your seed.')+
    '<section class="panel settings-panel"><h2>Confirmations</h2>'+preferenceRow('confirm_checks')+preferenceRow('confirm_shop_purchases')+'</section>'+
    '<section class="panel settings-panel"><h2>Layout</h2>'+preferenceRow('show_truck_inventory')+preferenceRow('hide_starter_equipment')+preferenceRow('show_activity_log')+preferenceRow('dark_mode')+'<label class="preference-row"><span><b>Truck equipment image size</b><small>Adjust the equipment icons in the truck inventory.</small></span><span class="icon-size-control"><input type="range" id="truck-icon-size" min="24" max="80" step="4" value="'+preferences.truck_icon_size+'" aria-label="Truck equipment image size"><output id="truck-icon-size-value">'+preferences.truck_icon_size+' px</output></span></label><div class="button-row">'+button('Reset Layout','reset-layout','secondary',settingsSaving?'disabled':'')+'</div></section>'+
    '<section class="panel settings-panel"><h2>Activity log</h2>'+preferenceRow('activity_black')+'<div class="preference-row"><span><b>Log text size</b><small>Change only the activity log text.</small></span><span class="font-stepper">'+button('−','log-font-down','secondary','aria-label="Decrease log text size" '+(settingsSaving||preferences.activity_font_size<=12?'disabled':''))+'<output>'+preferences.activity_font_size+' px</output>'+button('+','log-font-up','secondary','aria-label="Increase log text size" '+(settingsSaving||preferences.activity_font_size>=24?'disabled':''))+'</span></div></section>'+
    '<div class="button-row settings-footer">'+button('Restore defaults','reset-preferences','subtle')+'<span class="note" role="status" id="settings-status">'+(settingsSaving?'Saving…':'Preferences are saved on this computer.')+'</span></div>';
}
async function savePreferences(data){
  if(settingsSaving)return;
  settingsSaving=true;if(page==='settings')render();
  try{
    await widthSaveQueue;
    const response=await api('preferences',data);
    preferences={...DEFAULT_PREFERENCES,...response.preferences};
    if(!panelRole){if(!preferences.show_truck_inventory&&isDetached('truck'))dockPanel('truck');if(!preferences.show_activity_log&&isDetached('activity'))dockPanel('activity');}
    applyPreferences();
    toast('Settings saved');
  }catch(err){toast(err.message,true);}
  finally{settingsSaving=false;if(page==='settings')render();}
}
function render(){
  if(page==='yaml'||(!state&&page!=='settings'))return;
  const focus=document.activeElement;
  const inputId=focus?.dataset?.search?focus.id:null;
  const selection=inputId?[focus.selectionStart,focus.selectionEnd]:null;
  const scrolls={};
  document.querySelectorAll('[data-list]').forEach(el=>scrolls[el.dataset.list]=el.scrollTop);
  const renderers={journal,shop,settings:settingsPage,connection};
  const fallbackOpen=remainingAnchor?.closest?.('#page');
  $('#page').innerHTML=renderers[page]();
  if(fallbackOpen){remainingAnchor=$('#page [data-action="remaining"]');if(remainingAnchor)remainingAnchor.setAttribute('aria-expanded','true');else closeRemaining();}
  renderRemaining();
  document.querySelectorAll('[data-list]').forEach(el=>{if(el.dataset.list in scrolls)el.scrollTop=scrolls[el.dataset.list];});
  if(inputId){
    const replacement=document.getElementById(inputId);
    if(replacement){replacement.focus({preventScroll:true});replacement.setSelectionRange(...selection);}
  }
}
function updateHeader(){
  const s=$('#connection-status');s.className='connection-status '+(state.mode==='demo'?'demo':state.ready?'online':'');
  $('#connection-label').textContent=state.mode==='demo'?'Demo room':state.ready?'Connected':state.status==='Connecting…'?'Connecting…':'Connect';
  s.title=state.ready?'Manage connection':state.status;
  if($('#connection-message'))$('#connection-message').textContent=state.status;
}
async function refresh(force=false){
  if(pollRunning)return;
  pollRunning=true;
  try{
    const data=await api('state');const serialized=JSON.stringify(data);
    const wasReady=connectionWasReady;
    state=data;connectionWasReady=state.ready;
    if(data.preferences&&!dragging&&!layoutSaving&&!settingsSaving&&!iconSizing&&JSON.stringify(data.preferences)!==JSON.stringify(preferences)){preferences={...DEFAULT_PREFERENCES,...data.preferences};applyPreferences();if(page==='settings')render();}
    updateHeader();renderActivity();renderTruck();renderRemaining();
    if(panelRole==='truck'||panelRole==='activity'){previous=serialized;initialLoad=false;return;}
    if(panelRole==='journal'){initialLoad=false;page='journal';if(serialized!==previous||force)render();previous=serialized;return;}
    if(initialLoad){
      initialLoad=false;
      if(!['yaml','settings'].includes(page) && state.ready)setPage('journal');
      else if(!['yaml','settings'].includes(page))setPage('connection');
    }else if(!wasReady&&state.ready&&page==='connection'){
      // Hide the startup screen only after the server has synchronized.
      setPage('journal');
    }else if(wasReady&&!state.ready&&!['yaml','settings'].includes(page)){
      setPage('connection');
    }else if((serialized!==previous||force)&&!['yaml','settings'].includes(page)&&(page!=='connection'||force)){
      render();
    }
    previous=serialized;
  }catch(e){if(!state)$('#page').innerHTML='<div class="empty"><h2>Cannot reach the local Journal</h2><p>Launch the Python app and open its printed URL.</p></div>';}
  finally{pollRunning=false;}
}
function yamlObject(){return documentYaml[GAME];}
function yamlSetting(key,row){
  const v=yamlObject()[key];let control='';
  if(row.type==='Toggle')control='<input id="opt-'+key+'" type="checkbox" data-option="'+key+'" '+(v?'checked':'')+'>';
  else if(row.type==='Choice')control='<select id="opt-'+key+'" data-option="'+key+'">'+Object.keys(row.values).map(n=>'<option value="'+attr(n)+'" '+(v===n?'selected':'')+'>'+esc(n.replaceAll('_',' '))+'</option>').join('')+'</select>';
  else control='<input id="opt-'+key+'" type="number" min="'+row.range_start+'" max="'+row.range_end+'" step="1" data-option="'+key+'" value="'+attr(v)+'">';
  return '<div class="yaml-setting"><div><label for="opt-'+key+'">'+esc(row.display_name||key)+'</label><div class="setting-hint">'+esc(row.description||'')+'</div></div>'+control+'</div>';
}
async function renderYaml(){
  if(!options){try{options=await api('options');documentYaml=structuredClone(options.saved||options.defaults);}catch(e){toast(e.message,true);return;}}
  if(page!=='yaml')return;
  const groups={};
  Object.entries(options.schema).forEach(([key,row])=>(groups[row.group||'Other']??=[]).push(yamlSetting(key,row)));
  const d=documentYaml;
  const core={progression_balancing:{type:'Range',range_start:0,range_end:99,display_name:'Progression balancing',description:'Archipelago progression balancing percentage. Named values import as numbers: disabled = 0, normal = 50, extreme = 99.'},accessibility:{type:'Choice',values:{items:0,full:1,minimal:2,locations:3},display_name:'Accessibility',description:'Choose the generation accessibility policy.'}};
  $('#page').innerHTML=pageHead('YAML editor','Create or edit a Phasmophobia player configuration.',button('Reset defaults','yaml-reset','subtle'))+
    '<div class="notice">These options apply to newly generated seeds, not the room you are currently playing. Import supports ordinary single-player YAML; weighted settings are not altered silently.</div><div class="yaml-layout"><div><section class="panel yaml-group"><h2>Player details</h2><div class="form-field"><label for="yaml-name">Player slot name</label><input id="yaml-name" data-field="name" value="'+attr(d.name)+'" required></div><div class="form-field"><label for="yaml-description">Description</label><input id="yaml-description" data-field="description" value="'+attr(d.description||'')+'"></div>'+Object.entries(core).map(([k,r])=>yamlSetting(k,r)).join('')+'</section>'+Object.entries(groups).map(([g,rows])=>'<section class="panel yaml-group"><h2>'+esc(g)+'</h2>'+rows.join('')+'</section>').join('')+'</div><section class="panel yaml-preview"><h2>Player YAML</h2><div class="button-row">'+button('Import YAML','yaml-import','secondary')+button('Download .yaml','yaml-download')+button('Copy','yaml-copy','subtle')+'</div><input class="hidden" id="yaml-file" type="file" accept=".yaml,.yml,text/yaml,text/plain"><textarea id="yaml-output" readonly spellcheck="false" aria-label="Generated YAML"></textarea><small id="yaml-validation">Generating preview…</small><div class="note">For advanced weighted options, use a text editor. Unknown imported fields are preserved in the exported YAML; comments are not preserved.</div></section></div>';
  $('#yaml-file').addEventListener('change',async e=>{const file=e.target.files[0];if(!file)return;try{if(file.size>100000)throw Error('YAML file too large');const res=await api('yaml/import',{text:await file.text()});documentYaml=res.document;await renderYaml();toast('YAML imported');}catch(err){toast(err.message,true);}});
  await updateYaml();
}
let yamlGeneration=0,yamlSaveQueue=Promise.resolve();
async function updateYaml(){
  const generation=++yamlGeneration;
  const document=structuredClone(documentYaml);
  const task=yamlSaveQueue.then(()=>api('yaml/export',{document,save:true}));
  yamlSaveQueue=task.catch(()=>{});
  try{const response=await task;if(generation!==yamlGeneration)return;yamlText=response.yaml;if($('#yaml-output'))$('#yaml-output').value=yamlText;if($('#yaml-validation'))$('#yaml-validation').textContent='Valid · Saved locally · Ready for Archipelago generation';}
  catch(e){if(generation!==yamlGeneration)return;yamlText='';if($('#yaml-output'))$('#yaml-output').value='';if($('#yaml-validation'))$('#yaml-validation').textContent=e.message;}
}
document.addEventListener('input',e=>{
 const el=e.target;
 if(page==='settings'&&el.id==='truck-icon-size'){iconSizing=true;preferences.truck_icon_size=Number(el.value);$('#truck-icon-size-value').textContent=el.value+' px';resizeLayout();return;}
 if(page==='journal'&&el.dataset.search){
   searches[el.dataset.search]=el.value;
   refreshCollection(el.dataset.search);
   return;
 }
 if(page!=='yaml'||!documentYaml)return;
 if(el.dataset.option){yamlObject()[el.dataset.option]=el.type==='checkbox'?el.checked:el.type==='number'?(el.value===''?null:Number(el.value)):el.value;updateYaml();}
 if(el.dataset.field){documentYaml[el.dataset.field]=el.value;updateYaml();}
});
document.addEventListener('change',e=>{
 const el=e.target;
 if(page==='settings'&&el.id==='truck-icon-size'){iconSizing=false;savePreferences({truck_icon_size:Number(el.value)});return;}
 if(page==='settings'&&Object.hasOwn(PREFERENCE_ROWS,el.dataset.preference)){
   savePreferences({[el.dataset.preference]:el.checked});
 }
});
document.addEventListener('submit',async e=>{
 if(e.target.id==='activity-composer'){
   e.preventDefault();const input=$('#activity-message'),text=input.value.trim();
   if(!text||chatSending||!state?.ready||state.mode!=='live')return;
   chatSending=true;updateChatControls();
   try{await api('chat',{text});input.value='';await refresh(true);}
   catch(err){toast(err.message,true);}
   finally{chatSending=false;updateChatControls();if(!input.disabled)input.focus();}
   return;
 }
 if(e.target.id!=='connect-form')return;e.preventDefault();
 const f=new FormData(e.target);try{await api('connect',{room:f.get('room'),name:f.get('slot'),password:f.get('password')});$('#password').value='';await refresh();toast('Connecting to room…');}catch(err){toast(err.message,true);}
});
document.addEventListener('click',async e=>{
 const b=e.target.closest('button');
 if(remainingAnchor&&b!==remainingAnchor&&!e.target.closest('#remaining-panel')&&b?.dataset.action!=='remaining')closeRemaining();
 if(!b||b.disabled)return;
 if(b.dataset.page){setPage(b.dataset.page);return;}
 if(b.dataset.activity){activityFilter=b.dataset.activity;$('#activity-body').scrollTop=$('#activity-body').scrollHeight||0;activityFingerprint='';renderActivity();$('#activity-body').scrollTop=$('#activity-body').scrollHeight||0;return;}
 if(b.dataset.map){selectedMap=b.dataset.map;filters.maps='all';render();return;}
 if(b.dataset.filter){const section=b.dataset.section;if(Object.hasOwn(filters,section)){filters[section]=b.dataset.filter;render();}return;}
 const action=b.dataset.action;
 if(action==='open-shop'){await openShop();return;}
 if(action==='remaining'){toggleRemaining(b);return;}
 if(action==='close-remaining'){closeRemaining();return;}
 if(action?.startsWith('pop:')){openPanel(action.split(':')[1]);return;}
 if(action?.startsWith('focus:')){focusPanel(action.split(':')[1]);return;}
 if(action?.startsWith('dock:')){dockPanel(action.split(':')[1]);return;}
 if(action==='dock-panel'){if(desktopMode){nativePanelAction('dock_panel',panelRole);}else window.close();return;}
 if(action?.startsWith('nav:')){setPage(action.split(':')[1]);return;}
 if(action?.startsWith('jump:')){jump(action.split(':')[1]);return;}
 if(action==='connection'){setPage('connection');return;}
 if(action==='toggle-activity'||action==='toggle-truck'){
   const dock=$(action==='toggle-activity'?'#activity-dock':'#truck-inventory');
   const expanded=dock.classList.toggle('expanded');
   b.setAttribute('aria-expanded',String(expanded));b.textContent=expanded?'Collapse':'Expand';return;
 }
 if(action==='log-font-up'||action==='log-font-down'){await savePreferences({activity_font_size:Math.max(12,Math.min(24,preferences.activity_font_size+(action==='log-font-up'?1:-1)))});return;}
 if(action==='reset-layout'){await savePreferences(LAYOUT_DEFAULTS);return;}
 if(action==='reset-preferences'){await savePreferences(DEFAULT_PREFERENCES);return;}
 if(!action&&!b.dataset.check&&!b.dataset.buy&&!b.dataset.hint)return;
 if(busy)return;busy=true;
 try{
   if(b.dataset.hint){const item=b.dataset.hint;if(!state?.hint?.items.includes(item))return;const cost=state.mode==='demo'||state.hint.cost===0?'This hint is free.':'The room may spend hint points'+(item==='Progressive Difficulty'?' for multiple copies':'')+'.';if(!await confirmAction('Request hint for '+cleanItem(item)+'? '+cost,'Request hint','Request hint'))return;await api('hint',{item});toast(state.mode==='demo'?'Practice hint added to activity log':'Hint requested. Check the activity log.');}
   else if(b.dataset.check){const r=state.checks.find(x=>x.id===Number(b.dataset.check));if(!r||!await checkConfirmation(r.categories.includes('Victory Contracts')?'Confirm '+r.map+' — '+r.title+' completed?':'Confirm completed objective: '+r.name+'?','confirm_checks'))return;await api('check',{id:r.id});toast(state.mode==='demo'?'Demo check completed':'Check submitted; awaiting receipt');}
   else if(b.dataset.buy){const r=state.shop.find(x=>x.id===Number(b.dataset.buy));if(!r||!await checkConfirmation('Spend '+r.price+' Phasmocoin on '+r.item+' for '+(r.remote?r.recipient_name:'yourself')+'?','confirm_shop_purchases'))return;await api('buy',{id:r.id});toast(state.mode==='demo'?'Demo purchase completed':'Purchase submitted; awaiting receipt');}
   else if(action==='goal'){if(!await confirmAction('Submit victory and release all remaining checks? The room host controls whether release is permitted.','Submit victory','Submit victory'))return;await api('goal',{});toast('Victory submitted');}
   else if(action==='disconnect'){await api('disconnect',{});await refresh(true);setPage('connection');toast('Disconnected');return;}
   else if(action==='yaml-reset'){if(!await confirmAction('Reset all YAML options to the current defaults?','Reset YAML options','Reset'))return;documentYaml=structuredClone(options.defaults);await renderYaml();return;}
   else if(action==='yaml-import'){if(desktopMode){const result=await desktopApi().load_yaml();if(result){documentYaml=result;await renderYaml();toast('YAML imported');}}else $('#yaml-file').click();return;}
   else if(action==='yaml-download'||action==='yaml-copy'){await updateYaml();if(!yamlText)throw Error('Fix the YAML options before exporting.');if(action==='yaml-copy'){await navigator.clipboard.writeText(yamlText);toast('YAML copied');}else if(desktopMode){if(await desktopApi().save_yaml(documentYaml))toast('YAML saved');}else{const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([yamlText],{type:'text/yaml'}));link.download=(documentYaml.name.replace(/[^a-z0-9_-]/gi,'_')||'PhasmoPlayer')+'.yaml';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);toast('YAML downloaded');}return;}
   await refresh(true);
 }catch(err){toast(err.message,true);}finally{busy=false;}
});
document.addEventListener('pointerdown',e=>{
  const handle=e.target.closest('[data-resize]');if(!handle||panelRole||e.button!==0||settingsSaving)return;
  e.preventDefault();
  dragging={side:handle.dataset.resize,start:e.clientX,geometry:panelGeometry,original:{...preferences},changed:false};
  handle.setPointerCapture?.(e.pointerId);document.body.classList.toggle('resizing',true);
});
document.addEventListener('pointermove',e=>{
  if(!dragging)return;
  const {side,start,geometry,original}=dragging;
  if(!dragging.changed&&e.clientX===start)return;
  // Recompute from the starting geometry, so returning to the origin restores it.
  Object.assign(preferences,Object.fromEntries(Object.keys(LAYOUT_DEFAULTS).map(k=>[k,original[k]])));
  dragging.changed=resizeDivider(side,e.clientX-start,geometry,original)||dragging.changed;
  if(dragging.changed)resizeLayout();
});
async function finishResize(){
  if(!dragging)return;const {changed}=dragging;dragging=null;document.body.classList.toggle('resizing',false);
  if(changed)await persistWidth();
}
document.addEventListener('pointerup',finishResize);
document.addEventListener('pointercancel',finishResize);
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'){closeRemaining();return;}
  const side=e.target.dataset?.resize;if(!side||panelRole||settingsSaving||!['ArrowLeft','ArrowRight'].includes(e.key))return;
  e.preventDefault();
  if(resizeDivider(side,e.key==='ArrowRight'?20:-20))persistWidth();
});
window.addEventListener?.('resize',()=>{if(dragging)finishResize();resizeLayout();});
if(typeof ResizeObserver==='function')new ResizeObserver(()=>resizeLayout()).observe($('#workspace'));
window.addEventListener?.('scroll',positionRemaining,true);
async function boot(){setupPanel();await loadPreferences();await refresh(true);if(desktopMode){window.addEventListener?.('pywebviewready',checkWindows);checkWindows();}setInterval(()=>{checkWindows();refresh();},1200);}
boot();
