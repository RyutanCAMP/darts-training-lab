// Fast, offline regression of the actual phone handlers. Browser UI checks
// are separate in test_phone.py; this test uses no Firebase or board.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

for (const file of ['app.js', 'preview.html']) {
  const script = fs.readFileSync(new URL('../../'+file, import.meta.url), 'utf8');
  const src = script.slice(script.indexOf('const PHONE_REHIT_MS='), script.indexOf('function phoneStopListen'));
  const dart = (segment, phoneAt) => ({segment, score: segment==='IB'?50:1, inputSource:'phone', phoneAt});
  const state = {active:{id:'game', darts:[]}};
  let breakCount = 0, ignoredHits = 0, starts = 0, resultScrolls = 0;
  const c = vm.createContext({
    store:state, phone:{lastT:0,log:[],toPlay:true}, phoneRt:{seen:new Set()}, PHONE_SEGS:new Set(['IB','S1O','START','CHANGE']),
    PHONE_LOG_MAX:40, Date:{now:()=>10000}, achievementDelayTimer:null, roundBreakUntil:0, showResult:false,
    $:()=>({classList:{contains:()=>true}}), changeTab:()=>assert.fail('unexpected tab change'),
    add:(segment,_,zone,at)=>state.active.darts.push({...dart(segment,at),zone}),
    id:()=>String(Math.random()), curAim:()=>'BULL', persist:()=>true, render:()=>{}, playSound:()=>{},
    noteIgnoredHit:()=>{ignoredHits++}, sum:ds=>ds.reduce((n,d)=>n+d.score,0),
    board200sStart:()=>{starts++}, confirmResult:()=>{state.active={id:'next',darts:[]}},
    beginRoundBreak:()=>{breakCount++; c.roundBreakUntil=15000},
    closeSheets:()=>{}, scrollToResult:()=>{resultScrolls++},
    board200sStatus:()=>{}, label:x=>x, points:()=>1, phoneSave:()=>{}, phoneUi:()=>{}, toast:()=>{},
    recordError:(_,e)=>{throw e},
  });
  c.Date = class extends Date { static now(){return 10000} };
  vm.runInContext(src, c);
  const receive = (segs, live=true)=>c.phoneReceive(segs.map(([id,seg,t])=>({id,seg,t})),live);
  receive([['backlog','IB',1]],false);
  assert.equal(state.active.darts.length,0);
  receive([['a','IB',1000],['b','S1O',1199],['c','S1O',1200]]);
  assert.deepEqual(state.active.darts.map(x=>x.segment),['IB','S1']);
  assert.equal(c.phone.log.find(x=>x.id==='b').skip,'duplicate');
  receive([['red0','CHANGE',1300]]);
  assert.equal(state.active.darts.at(-1).segment,'SKIP');
  assert.equal(state.active.darts[0].score,50);
  assert.equal(state.active.darts.at(-1).score,0);
  assert.equal(breakCount,1);
  receive([['a','IB',1000],['rest-hit','IB',1500],['rest-red','CHANGE',1600]]);
  assert.equal(ignoredHits,1);
  assert.equal(state.active.darts.length,3);
  assert.equal(breakCount,1);
  c.roundBreakUntil=0;
  receive([['idle-red','CHANGE',1700],['next','IB',1800]]);
  assert.equal(state.active.darts.at(-1).segment,'IB');
  assert.equal(state.active.darts.length,4);
  state.active.darts=Array.from({length:22},()=>dart('IB',1900));
  receive([['final-red','CHANGE',2200],['start','START',2300]]);
  assert.equal(state.active.darts.length,24);
  assert.equal(state.active.darts.at(-1).segment,'SKIP');
  assert.equal(breakCount,1);
  assert.equal(starts,1);
  assert.equal(c.showResult,true);
  assert.equal(resultScrolls,1);
  console.log('PASS '+file+': PHONE boundaries, batch, rest, SKIP, final round and START');
}
