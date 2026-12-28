// Dependency-free frontend state and markup tests using a mock DOM and API.
// Real layout rendering requires a browser; this intentionally doesn't fake it.
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const staticDir=path.join(__dirname,'..','phasmophobia_manual','journal','static');
const source=fs.readFileSync(path.join(staticDir,'app.js'),'utf8');
const html=fs.readFileSync(path.join(staticDir,'index.html'),'utf8');
const css=fs.readFileSync(path.join(staticDir,'style.css'),'utf8');
assert.deepEqual([...html.matchAll(/data-page="([^"]+)" class="nav/g)].map(x=>x[1]),['journal','yaml','settings']);
assert.match(css,/\.check-box\{width:40px;height:40px/);
assert.match(html,/<aside class="activity-dock"/);
assert.match(css,/\.activity-dock\{[\s\S]*?position:sticky/);
assert.match(css,/background-image:url\("\/art\/equipment\.webp"\)/);
assert(!html.includes('class="top-wallet"'));
assert(html.includes('Remaining Equipment'));
assert(css.includes('url("/art/maps.webp")'));
assert(css.includes('.map-tile.locked{background:#e0b6a7'));
const elements=new Map(),listeners={};
function element(id,attrs={}){
 if(!elements.has(id))elements.set(id,{id,dataset:{},className:'',innerHTML:'',textContent:'',title:'',scrollTop:0,scrollHeight:300,clientHeight:150,clientWidth:1600,style:{setProperty(){}} ,getBoundingClientRect(){return {left:20,right:310,top:490,width:310};},closest(){return null;},focus(){},
   classList:{classes:new Set(),toggle(c,force){const enabled=force===undefined?!this.classes.has(c):force;enabled?this.classes.add(c):this.classes.delete(c);return enabled;},contains(c){return this.classes.has(c);}},setAttribute(){},removeAttribute(){},addEventListener(){},...attrs});
 return elements.get(id);
}
const page=element('#page'), nav=['journal','yaml','settings'].map(p=>element('nav-'+p,{dataset:{page:p}}));
for(const id of ['#wallet','#connection-status','#connection-label','#shop-badge','#toast','#connection-message','#yaml-file','#yaml-output','#yaml-validation','#activity-status','#activity-body','#activity-dock','#activity-toggle','#activity-message','#activity-send','#workspace','#truck-inventory','#truck-summary','#truck-cargo','#truck-hint-summary','#confirmation','#confirm-title','#confirm-message','#confirm-accept','#truck-toggle','#remaining-panel','#remaining-content','#detached-controls','#popup-heading','#popup-title','#main-content'])element(id);
const activityButtons=['all','mine'].map(k=>element('activity-'+k,{dataset:{activity:k}}));
const ghostList=element('ghostList',{dataset:{list:'ghosts'}}),cursedList=element('cursedList',{dataset:{list:'cursed'}});
const document={
  activeElement:null,body:element('body'), querySelector(sel){if(sel==='[data-list="ghosts"]')return ghostList;if(sel==='[data-list="cursed"]')return cursedList;return elements.get(sel)||null;},
  querySelectorAll(sel){if(sel==='.nav')return nav;if(sel==='[data-activity]')return activityButtons;if(sel==='[data-list]'&&page.innerHTML.includes('class="discovery-list"'))return [ghostList,cursedList];return [];},
  getElementById(id){return elements.get('#'+id)||null;},addEventListener(type,f){listeners[type]=f;}
};
const stateFixture=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
let response=stateFixture.offline, requests=[], confirmations=[], confirmResult=true;
let prefs={confirm_checks:true,confirm_shop_purchases:true,show_activity_log:true,show_truck_inventory:true,hide_starter_equipment:false,dark_mode:false,truck_share:215,journal_share:555,activity_share:230,truck_icon_size:72,activity_black:false,activity_font_size:15};
const dialog=element('#confirmation');
dialog.addEventListener=(type,fn)=>{if(type==='close')dialog.onClose=fn;};
dialog.showModal=()=>{confirmations.push(element('#confirm-message').textContent);dialog.returnValue=confirmResult?'ok':'cancel';dialog.onClose();};
const context=vm.createContext({console,document,location:{hash:'#token=test',pathname:'/'},
 sessionStorage:{getItem:()=>null,setItem:()=>{}},history:{replaceState(){}},URLSearchParams,
 window:{scrollTo(){},innerWidth:1600,innerHeight:900,addEventListener(){},open:()=>({closed:false,focus(){},close(){this.closed=true;}})},structuredClone,matchMedia:()=>({matches:true}),setTimeout:()=>1,clearTimeout(){},setInterval(){},
 confirm:message=>{confirmations.push(message);return confirmResult;},
 fetch:async (url,config)=>({ok:true,json:async()=>{
   requests.push(url);
   if(url.endsWith('/api/preferences')){if(config.method==='POST')prefs={...prefs,...JSON.parse(config.body)};return {preferences:prefs};}
   if(url.endsWith('/api/options'))return stateFixture.options;
   if(url.endsWith('/api/yaml/export'))return {yaml:JSON.stringify(JSON.parse(config.body).document)};
   return response;
 }})});
vm.runInContext(source,context);
const run=x=>vm.runInContext(x,context);
const tick=()=>new Promise(r=>setImmediate(r));
(async()=>{
 await tick();
 assert.equal(run('page'),'connection');assert.match(page.innerHTML,/id="connect-form"/);assert.match(page.innerHTML,/Begin investigation/);assert.match(page.innerHTML,/Server port/);assert.match(page.innerHTML,/placeholder="12345"/);assert.doesNotMatch(page.innerHTML,/Open demo|Practice room/);
 // Server sync transitions to the main view exactly when ready.
 response=structuredClone(stateFixture.demo);response.mode='live';response.ready=true;response.name='Chase';
 await run('refresh()');
 assert.equal(run('page'),'journal');
 for(const id of ['overview','investigations','discoveries'])assert.match(page.innerHTML,new RegExp('id="'+id+'"'));
 assert.match(page.innerHTML,/Ghost discoveries/);assert.match(page.innerHTML,/Cursed objects/);assert.doesNotMatch(page.innerHTML,/id="connect-form"/);
 assert.doesNotMatch(page.innerHTML,/Progressive difficulty/);
 assert.doesNotMatch(page.innerHTML,/id="activity"/);
 assert.match(element('#activity-body').innerHTML,/4 <span class="item-color item-soul">Souls/);
 assert.doesNotMatch(page.innerHTML,/gear-card/);
 assert.doesNotMatch(page.innerHTML,/RNG|View checklist|Open shop|demo-reroll|victory-check/);
 assert.match(page.innerHTML,/data-action="open-shop"/);
 assert.match(element('#truck-summary').innerHTML,/Open Shop/);
 assert.match(element('#truck-summary').innerHTML,new RegExp('nav-count\">'+run('affordableShopCount()')+'<'));
 assert.match(page.innerHTML,/map-art/);
 assert.match(element('#activity-body').innerHTML,/PEAK Player sent/);
 run("activityFilter='mine';renderActivity()");
 assert.doesNotMatch(element('#activity-body').innerHTML,/PEAK Player sent/);
 assert.match(element('#activity-body').innerHTML,/4 <span class="item-color item-soul">Souls/);
 run("activityFilter='all';renderActivity()");
 assert.match(element('#activity-body').innerHTML,/PEAK Player sent/);
 assert.match(element('#truck-summary').innerHTML,/18/);
 assert.match(element('#truck-summary').innerHTML,/Intermediate/);
 for(const g of response.gear)assert.equal(element('#truck-cargo').innerHTML.includes('aria-label="'+g.name+'"'),g.unlocked);
 assert.match(run('remainingMarkup()'),/Locked difficulties/);
 assert.match(element('#truck-hint-summary').textContent,/hints|hint points/);
 assert.doesNotMatch(run('remainingMarkup()'),/hint-summary/);
 assert.match(run('remainingMarkup()'),/data-hint="Progressive Difficulty"/);
 for(const g of response.gear){assert.equal(run('remainingMarkup()').includes('<b>'+g.name+'</b>'),!g.unlocked);}
 assert.match(run('remainingMarkup()'),/remaining-icon/);
 const anchor=element('remaining-button',{dataset:{action:'remaining'}});
 context.testAnchor=anchor;
 run('toggleRemaining(testAnchor)');
 assert.equal(run('page'),'journal');assert(!element('#remaining-panel').hidden);
 run('closeRemaining()');assert(element('#remaining-panel').hidden);
 assert.match(run('remainingMarkup()'),/data-hint=/);
 run("setPage('settings')");
 for(const [key,on] of Object.entries(prefs).filter(([k,v])=>typeof v==='boolean')){const regex=new RegExp('data-preference="'+key+'" role="switch" checked');on?assert.match(page.innerHTML,regex):assert.doesNotMatch(page.innerHTML,regex);}
 await run("savePreferences({hide_starter_equipment:true})");
 for(const g of response.gear)assert.equal(element('#truck-cargo').innerHTML.includes('aria-label="'+g.name+'"'),g.unlocked&&g.randomized);
 assert.match(element('#truck-summary').innerHTML,/Intermediate/);
 await run("savePreferences({hide_starter_equipment:false})");
 assert.equal(await run("checkConfirmation('first','confirm_checks')"),true);
 assert.equal(confirmations.length,1);
 confirmResult=false;
 assert.equal(await run("checkConfirmation('deny','confirm_shop_purchases')"),false);
 await run("savePreferences({confirm_checks:false,show_activity_log:false})");
 assert.equal(element('#activity-dock').hidden,true);
 assert.equal(element('#truck-inventory').hidden,false);
 assert(element('#workspace').classList.contains('hide-activity'));
 assert.equal(await run("checkConfirmation('skip check','confirm_checks')"),true);
 assert.equal(confirmations.length,2);
 assert.equal(await run("checkConfirmation('shop still requires confirmation','confirm_shop_purchases')"),false);
 await run("savePreferences({confirm_shop_purchases:false,show_truck_inventory:false})");
 assert.equal(element('#truck-inventory').hidden,true);
 assert(element('#workspace').classList.contains('hide-truck'));
 assert.equal(await run("checkConfirmation('skip buy','confirm_shop_purchases')"),true);
 assert.equal(confirmations.length,3);
 await run("savePreferences(DEFAULT_PREFERENCES)");
 assert.equal(element('#truck-inventory').hidden,false);
 assert.equal(element('#activity-dock').hidden,false);
 assert.deepEqual(prefs,{confirm_checks:true,confirm_shop_purchases:true,show_activity_log:true,show_truck_inventory:true,hide_starter_equipment:false,dark_mode:false,truck_share:215,journal_share:555,activity_share:230,truck_icon_size:72,activity_black:false,activity_font_size:15});
 confirmResult=true;
 run("setPage('journal')");
 assert.equal(run('equipmentArt.length'),24);
 assert.equal(run('state.gear.filter(g=>equipmentArt.includes(g.name)).length'),22);
 assert.match(run("art('Dowsing Rods')"),/--sprite-x:60%;--sprite-y:100%/);
 assert.match(run("art('Soul')"),/--sprite-x:80%;--sprite-y:100%/);
 for(const [name,position] of Object.entries({'Sound Sensor':'0%;--sprite-y:100%','Sanity Medication':'100%;--sprite-y:100%'})){
   const markup=run('art('+JSON.stringify(name)+')');
   assert(markup.includes('revised-art'));assert(markup.includes('--sprite-x:'+position));
 }
 for(const name of ['Thermometer','Motion Sensor','D.O.T.S. Projector','Spirit Box','Igniter'])assert.match(run('art('+JSON.stringify(name)+')'),/alpha6-art/);
 await run('savePreferences({dark_mode:true})');assert(document.body.classList.contains('dark-mode'));
 await run('savePreferences({dark_mode:false})');assert(!document.body.classList.contains('dark-mode'));
 assert.equal(run('preferences.truck_icon_size'),72);
 // At every viewport, visible tracks consume exactly the available space.
 for(const total of [400,650,760,1000,1560,2500,4000]){
   for(const roles of [['truck','journal','activity'],['truck','journal'],['journal','activity'],['journal']]){
     const g=run('computeGeometry('+total+','+JSON.stringify(roles)+',DEFAULT_PREFERENCES)');
     assert(Math.abs(Object.values(g.widths).reduce((a,b)=>a+b,0)-total)<.01);
     for(const r of roles)assert(g.widths[r]>=g.minima[r]-.01);
   }
 }
 const oldTruck=run('panelGeometry.widths.truck'),oldJournal=run('panelGeometry.widths.journal'),oldActivity=run('panelGeometry.widths.activity');
 assert(run('resizeDivider("truck",60)'));
 assert(Math.abs(run('panelGeometry.widths.truck')-oldTruck-60)<3);
 assert(Math.abs(run('panelGeometry.widths.journal')-oldJournal+60)<3);
 assert(Math.abs(run('panelGeometry.widths.activity')-oldActivity)<3);
 await run('persistWidth()');
 assert.equal(prefs.truck_share+prefs.journal_share+prefs.activity_share,1000);
 await run('savePreferences({truck_icon_size:64,activity_black:true,activity_font_size:19,dark_mode:true})');
 assert(element('#activity-dock').classList.contains('black-log'));
 run("setPage('settings')");
 assert.match(page.innerHTML,/Reset Layout/);assert.match(page.innerHTML,/Black activity log/);
 assert.match(page.innerHTML,/19 px/);
 await run('savePreferences(LAYOUT_DEFAULTS)');
 assert.equal(prefs.truck_share,215);assert.equal(prefs.journal_share,555);assert.equal(prefs.activity_share,230);
 assert.equal(prefs.truck_icon_size,64);assert.equal(prefs.activity_font_size,19);assert.equal(prefs.activity_black,true);assert.equal(prefs.dark_mode,true);
 assert.equal(element('#activity-message').disabled,false);
 element('#activity-message').value='!players';
 await listeners.submit({target:{id:'activity-composer'},preventDefault(){}});
 assert(requests.includes('/api/chat'));assert.equal(element('#activity-message').value,'');
 await run('savePreferences(DEFAULT_PREFERENCES)');
 run("setPage('journal')");
 run('openPanel("truck")');assert(run('isDetached("truck")'));assert(element('#truck-inventory').hidden);
 assert.match(element('#detached-controls').innerHTML,/Dock back/);
 run('dockPanel("truck")');assert(!run('isDetached("truck")'));assert(!element('#truck-inventory').hidden);
 run('openPanel("activity");panelWindows.activity.closed=true;checkWindows()');
 assert(!run('isDetached("activity")'));assert(!element('#activity-dock').hidden);
 run('openPanel("journal")');assert.match(page.innerHTML,/Journal is popped out/);
 run('dockPanel("journal")');assert.match(page.innerHTML,/Investigation Journal/);
 response=structuredClone(response);const newGear=response.gear.find(g=>!g.unlocked);newGear.unlocked=true;response.coin.balance=23;response.souls=7;response.difficulty='Professional';
 await run('refresh()');
 assert.match(element('#truck-summary').innerHTML,/23/);assert.match(element('#truck-summary').innerHTML,/Professional/);
 assert(element('#truck-cargo').innerHTML.includes('aria-label="'+newGear.name+'"'));
 assert.equal(run('state.checks.length'),stateFixture.demo.checks.length);
 const startingGhosts=run("selectedRows(state.checks.filter(r=>r.categories.includes('Ghost Discoveries')),'ghosts').length");
 run("filters.ghosts='done';render();");
 assert.equal(run('filters.cursed'),'all');assert.equal(run('filters.maps'),'all');
 assert(run("selectedRows(state.checks.filter(r=>r.categories.includes('Ghost Discoveries')),'ghosts').length")<=startingGhosts);
 run("searches.cursed='mirror';refreshCollection('cursed')");
 assert.match(cursedList.innerHTML,/Mirror/i);
 assert.doesNotMatch(cursedList.innerHTML,/Ouija/i);
 // Map selection stays on Journal; prior filters remain scoped.
 const target=response.maps[1].name;
 run('selectedMap='+JSON.stringify(target)+";filters.maps='all';render()");
 assert.equal(run('page'),'journal');assert.match(page.innerHTML,new RegExp('aria-pressed="true"'));
 await run('openShop()');assert.equal(run('page'),'shop');assert.match(page.innerHTML,/Phasmocoin shop/);assert.match(page.innerHTML,/data-action="nav:journal"[^>]*>Go back to Journal<\/button>/);assert.match(page.innerHTML,/data-buy=/);assert(page.innerHTML.includes('archipelago.webp'));assert.match(page.innerHTML,/difficulty-icon/);assert.match(page.innerHTML,/wallet-coin/);assert.match(page.innerHTML,/price-coin/);assert.doesNotMatch(page.innerHTML,/Always open|Recipient: You|Buy actual seed items|>Unlock</);assert.match(page.innerHTML,/phasmocoin-art/);
 const backButton={disabled:false,dataset:{action:'nav:journal'}};await listeners.click({target:{closest:()=>backButton}});assert.equal(run('page'),'journal');assert.equal(run('selectedMap'),target);await run('openShop()');
 assert.equal(run('offerType({item:"Map Access - Point Hope"})'),"Location");assert.equal(run('offerType({item:"Equipment Unlock - Sound Sensor"})'),"Equipment");
 response=structuredClone(response);response.activity.unshift({text:'Test item delivered <unsafe>',kind:'item'});await run('refresh()');
 assert.equal(run('page'),'shop');assert.match(element('#activity-body').innerHTML,/Test item delivered &lt;unsafe&gt;/);
 assert.doesNotMatch(element('#activity-body').innerHTML,/<unsafe>/);
 assert(element('#activity-body').innerHTML.indexOf('PEAK Player sent')<element('#activity-body').innerHTML.indexOf('Test item delivered'));
 assert.match(element('#activity-body').innerHTML,/item-progression/);
 run("setPage('yaml')");await tick();assert.equal(run('page'),'yaml');assert.match(page.innerHTML,/YAML editor/);assert.match(page.innerHTML,/Starting map/);assert.match(page.innerHTML,/Exclude large maps/);assert.match(page.innerHTML,/data-option="exclude_large_maps"/);assert.match(page.innerHTML,/Exclude medium maps/);assert.match(page.innerHTML,/data-option="exclude_medium_maps"/);assert.match(page.innerHTML,/yaml-download/);
 response=structuredClone(response);response.activity.unshift({text:'Another received item',kind:'item'});await run('refresh()');
 assert.equal(run('page'),'yaml');assert.match(element('#activity-body').innerHTML,/Another received item/);
 run("setPage('journal')");assert.equal(run('page'),'journal');assert.equal(run('selectedMap'),target);
 // Manually open connection controls while online, then return.
 run("setPage('connection')");assert.match(page.innerHTML,/Manage connection/);assert.match(page.innerHTML,/Return to journal/);
 run("setPage('journal')");assert.match(page.innerHTML,/Investigation Journal/);
 // Disconnect restores startup; YAML remains accessible without a room.
 response=stateFixture.offline;await run('refresh()');
 assert.equal(run('page'),'connection');assert.match(page.innerHTML,/Begin investigation/);assert.match(page.innerHTML,/Server port/);assert.match(page.innerHTML,/placeholder="12345"/);assert.doesNotMatch(page.innerHTML,/Open demo|Practice room/);
 run("setPage('yaml')");await tick();assert.equal(run('page'),'yaml');assert.match(page.innerHTML,/YAML editor/);
 response=stateFixture.demo;await run('refresh()');assert.equal(run('page'),'yaml'); // don't interrupt edits
 run("setPage('journal')");assert.equal(run('page'),'journal');
 assert.match(page.innerHTML,/Demo mode/);
 assert.doesNotMatch(page.innerHTML,/Reroll seed|demo-goal:maps|Practice seed/);
 // Feed internally generated test state, not a player-accessible demo action.
 response=structuredClone(stateFixture.maps);await run('refresh(true)');
 assert.doesNotMatch(element('#truck-summary').innerHTML,/Souls/);
 assert.match(page.innerHTML,/Map Win · Nightmare/);assert.match(page.innerHTML,/Perfect investigation on Nightmare/);
 const early=run("state.checks.find(r=>r.title==='Complete all 3 optional objectives'&&r.can_submit&&!r.accessible)");
 assert(early,'fixture must include an out-of-logic but submittable check');
 const earlyMarkup=run('checkRow('+JSON.stringify(early)+')');
 assert.doesNotMatch(earlyMarkup,/disabled/);
 assert.match(earlyMarkup,/Only submit after completing all 3 objectives/);
 run("filters.maps='available'");
 assert(run('selectedRows(['+JSON.stringify(early)+'],"maps").length')===1);
 run("filters.maps='all'");
 const lockedEarly=run("state.checks.find(r=>r.title==='Complete all 3 optional objectives'&&!r.can_submit)");
 assert.match(run('checkRow('+JSON.stringify(lockedEarly)+')'),/disabled/);
 const selected=run("state.checks.find(r=>r.map===selectedMap&&r.categories.includes('Victory Contracts'))");
 assert.equal(page.innerHTML.split('data-check="'+selected.id+'"').length,2);
 assert.match(page.innerHTML,new RegExp('data-check="'+selected.id+'"[^>]*disabled'));
 run("filters.maps='done';render()");
 assert.match(page.innerHTML,/victory-check/);
 response=structuredClone(stateFixture.demo);await run('refresh(true)');
 assert.doesNotMatch(page.innerHTML,/victory-check/);
 // A separate VM stands in for each actual popup, keeping its own DOM/session
 // state while polling the same API data. Verify that no other panel is shown.
 for(const role of ['journal','truck','activity']){
   const localElements=new Map();
   const get=id=>{if(!localElements.has(id)){
     const klass={classes:new Set(),toggle(c,force){force?this.classes.add(c):this.classes.delete(c);return !!force;},contains(c){return this.classes.has(c);}};
     localElements.set(id,{dataset:{},classList:klass,style:{setProperty(){}},innerHTML:'',textContent:'',hidden:false,setAttribute(){},removeAttribute(){},addEventListener(){},scrollTop:0,scrollHeight:100,clientHeight:100,clientWidth:440});}
     return localElements.get(id);
   };
   const popupDoc={body:get('body'),querySelector:get,querySelectorAll:()=>[],getElementById:id=>get('#'+id),addEventListener(){},activeElement:null};
   const popup=vm.createContext({console,document:popupDoc,location:{search:'?panel='+role,hash:'#token=test',pathname:'/'},
     sessionStorage:{getItem:()=>null,setItem(){}},history:{replaceState(){}},URLSearchParams,structuredClone,
     window:{scrollTo(){},innerWidth:440,innerHeight:740,addEventListener(){}},setTimeout:()=>1,setInterval(){},clearTimeout(){},confirm:()=>true,
     fetch:async url=>({ok:true,json:async()=>url.endsWith('/preferences')?{preferences:{...prefs}}:{...response,preferences:{...prefs}}})
   });
   vm.runInContext(source,popup);await tick();
   assert(popupDoc.body.classList.contains('popup-'+role));
   assert.equal(get('#truck-inventory').hidden,role!=='truck');
   assert.equal(get('#activity-dock').hidden,role!=='activity');
   assert.equal(get('#main-content').hidden,role!=='journal');
   if(role==='journal')assert.match(get('#page').innerHTML,/Investigation Journal/);
   if(role==='truck')assert.match(get('#truck-summary').innerHTML,/Phasmocoin/);
   if(role==='activity')assert.match(get('#activity-body').innerHTML,/Demo room loaded/);
 }
 console.log('PASS: main tabs, locked equipment panel and hints, pop-out and dock state, resizing, dark mode, map wins, activity order/colors/filtering, shop cleanup, equipment art, YAML, preferences and connection transitions.');
})().catch(err=>{console.error(err);process.exitCode=1;});
