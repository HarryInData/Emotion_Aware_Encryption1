// Exercise the capture controller with mock media devices, no camera permissions required.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync(__dirname+'/../python/frontend/camera.html', 'utf8');
const source = html.split('<script>')[1].split('</script>')[0];

function controller(deny=false) {
  const nodes = {}, events = {}, sent = [];
  const track = {stopped:false, stop(){this.stopped=true}};
  let frame = 0;
  const get = selector => nodes[selector] ??= {};
  Object.assign(get('video'), {play:async()=>{}, readyState:4, videoWidth:1280, videoHeight:960});
  const context = {
    document: {
      querySelector:get, body:{style:{}}, addEventListener:(event,fn)=>events[event]=fn,
      createElement:()=>({getContext:()=>({drawImage(){}}),toDataURL:()=> 'data:image/jpeg;base64,'+(++frame)})
    },
    window:{location:{origin:"http://localhost"},addEventListener:(event,fn)=>events[event]=fn},
    parent:{postMessage:msg=>sent.push(msg)},
    navigator:{mediaDevices:{getUserMedia:async options=>{
      assert.equal(options.audio,false);
      if(deny) throw {name:'NotAllowedError'};
      return {getTracks:()=>[track],getVideoTracks:()=>[track]};
    }}},
    ResizeObserver:class {observe(){}}, setTimeout:fn=>queueMicrotask(fn)
  };
  vm.runInNewContext(source,context);
  assert.equal(sent[0].type, 'streamlit:componentReady');
  events.message({source:context.parent,data:{type:'streamlit:render',args:{frames:5}}});
  return {get,track,results:()=>sent.filter(m=>m.type==='streamlit:setComponentValue')};
}

test('five captures, camera released, one JSON result', async()=>{
  const {get,track,results}=controller();
  await get('#start').onclick();
  await get('#capture').onclick();
  assert.equal(results().length,1);
  assert.equal(results()[0].dataType,'json');
  assert.deepEqual(Array.from(results()[0].value),['1','2','3','4','5']);
  assert.ok(track.stopped);
  assert.equal(get('video').srcObject,null);
});

test('stopping in the middle discards the burst', async()=>{
  const {get,track,results}=controller();
  await get('#start').onclick();
  const capture=get('#capture').onclick();
  get('#stop').onclick();
  await capture;
  assert.ok(track.stopped);
  assert.equal(results().length,0);
});

test('permission denied allows retry', async()=>{
  const {get,results}=controller(true);
  await get('#start').onclick();
  assert.match(get('#status').textContent,/Allow camera access/);
  assert.equal(get('#start').disabled,false);
  assert.equal(results().length,0);
});
