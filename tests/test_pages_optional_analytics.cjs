'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const repo = path.join(__dirname, '..');
const html = fs.readFileSync(path.join(repo,'deployment/static_index.html'),'utf8');
const template = fs.readFileSync(path.join(repo,'_includes/head-custom.html'),'utf8');
const analyticsSource = fs.readFileSync(path.join(repo,'assets/optional-analytics.js'),'utf8');
assert(template.includes("'/assets/optional-analytics.js' | relative_url"));
assert(html.includes('../assets/optional-analytics.js'));
const estimatorSource = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const basePath='/vocal-height-guesser/';
const estimatorPath=basePath+'deployment/static_index.html';
function init({pathname=estimatorPath,origin='https://dejoski.github.io',privacy={},configured=true}={}) {
  const elements=new Map(), scripts=[], pending=[];
  const make=()=>({style:{},handlers:{},children:[],addEventListener(e,f){this.handlers[e]=f;},setAttribute(){},append(...c){this.children.push(...c);},prepend(c){this.children.unshift(c);}});
  const el=k=>{if(!elements.has(k))elements.set(k,make());return elements.get(k);};
  const ctx={
    location:{origin,pathname,href:origin+pathname+'?private=secret#privatehash'},
    navigator:privacy,console:{error(){},log(){}},alert(){},
    document:{readyState:'loading',referrer:'https://private.invalid/?email=secret',
      getElementById:el,querySelector(s){return s.startsWith('input[')?{value:'female'}:el(s);},
      querySelectorAll(){return [];},createElement(tag){const e=make();e.tag=tag;return e;},
      createTextNode(text){return text;},body:el('body'),head:{appendChild(s){scripts.push(s);}},
      addEventListener(e,f){assert.equal(e,'DOMContentLoaded');pending.push(f);}},
    FormData:class { append(){} },fetch(){throw Error('Static calculation unexpectedly made a network call');}
  };
  ctx.window=ctx;
  vm.createContext(ctx);
  // No live ID or network: only inject a mock ID into this execution, never the source.
  assert(analyticsSource.includes("const measurementId = 'G-LZT9JX6HJB';"));
  vm.runInContext(analyticsSource.replace("const measurementId = 'G-LZT9JX6HJB';",configured?"const measurementId = 'G-TESTONLY';":"const measurementId = '';"),ctx);
  if(pathname===estimatorPath)vm.runInContext(estimatorSource,ctx);
  pending.forEach(f=>f());
  const section=el('main').children.find(e=>e.id==='analyticsPreferences');
  const checkbox=section?.children[0]?.children[0];
  function consent(v){if(checkbox){checkbox.checked=v;checkbox.handlers.change();}}
  function events(){return Array.from(ctx.dataLayer||[],x=>Array.from(x)).filter(x=>x[0]==='event');}
  function click(v){el('frequencyInput').value=v;el('analyzeButton').handlers.click();}
  return {ctx,checkbox,consent,events,click,el,scripts};
}
const off=init({configured:false});assert(!off.checkbox);off.click(212.3456789);assert.equal(off.el('resultCard').style.display,'block');assert.equal(off.scripts.length,0);
const root=init({pathname:basePath});assert(root.checkbox);root.consent(true);assert.deepEqual(root.events().map(x=>x[1]),['page_view']);assert.equal(root.ctx.vocalUsage.track('estimate_started'),false);
const p=init();p.click(212.3456789);assert.equal(p.el('resultCard').style.display,'block');assert.equal(p.scripts.length,0);p.consent(true);p.click('invalid');assert.deepEqual(p.events().map(x=>x[1]),['page_view']);p.click(212.3456789);
assert.deepEqual(p.events().map(x=>x[1]),['page_view','estimate_started','estimate_completed']);
for(const e of p.events()){
  assert.equal(e[2].page_location,'https://dejoski.github.io'+estimatorPath);
  assert.equal(e[2].page_referrer,'');
  assert.deepEqual(Object.keys(e[2]).sort(),['ignore_referrer','page_location','page_referrer','page_title','send_to']);
}
assert(!JSON.stringify(p.ctx.dataLayer).includes('212.3456789'));assert(!JSON.stringify(p.ctx.dataLayer).includes('private'));assert(!JSON.stringify(p.ctx.dataLayer).includes('female'));
assert.equal(p.scripts[0].referrerPolicy,'no-referrer');
p.consent(false);assert.equal(p.ctx['ga-disable-G-TESTONLY'],true);p.click(210);assert.equal(p.events().length,3);
p.consent(true);p.click(210);assert.equal(p.events().length,5);assert.equal(p.scripts.length,1);
for(const opts of [{pathname:'/other-project/'},{origin:'https://preview.invalid'},{privacy:{globalPrivacyControl:true}},{privacy:{doNotTrack:'1'}}]) {
  const q=init(opts);assert(!q.checkbox);q.consent(true);assert.equal(q.scripts.length,0);
}
console.log('PASS: root documentation page view only, existing static estimator local prediction, opt-in and withdrawal, exact host/path gate, privacy signals, no remote requests or sensitive payload.');
