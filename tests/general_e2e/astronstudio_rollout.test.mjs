import assert from 'node:assert/strict';
import test from 'node:test';
import { createHash } from 'node:crypto';
import { mkdtemp, writeFile, readFile, rm, symlink } from 'node:fs/promises';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { analyzeRollout, createRolloutSupplement, verifyRolloutSupplement } from '../../tools/report/e2e-shared/general-resource-supplements/astronstudio-rollout.mjs';
const sha=b=>createHash('sha256').update(b).digest('hex');
test('rollout library imports from stdin without treating dash as a file entrypoint',async()=>{
  const root=await mkdtemp(join(tmpdir(),'rollout-stdin-'));
  try {
    const uri=new URL('../../tools/report/e2e-shared/general-resource-supplements/astronstudio-rollout.mjs',import.meta.url).href;
    const output=execFileSync(process.execPath,['--input-type=module','-'],{
      input:`import {analyzeRollout} from ${JSON.stringify(uri)}; console.log(typeof analyzeRollout);`,cwd:root,encoding:'utf8'});
    assert.equal(output.trim(),'function');
  } finally {await rm(root,{recursive:true,force:true});}
});
const state={identity:{batch_id:'b',unit_id:'u',task_id:'t',attempt_id:'a'},phase:'COMPLETED',harness:{id:'astronstudio'},
  prompt:{send_status:'sent',sha256:sha('task prompt')},session:{session_id:'s',turn_id:'t1',cwd:'/task',verified:true}};
const usage=n=>({input_tokens:10*n,cached_input_tokens:4*n,output_tokens:2*n,reasoning_output_tokens:n,total_tokens:12*n});
const event=(type,payload)=>({type,payload});
const token=(total,last=1)=>event('event_msg',{type:'token_count',info:{total_token_usage:usage(total),last_token_usage:usage(last)}});
function fixture(){return [
  event('session_meta',{id:'s',cwd:'/task'}),
  event('event_msg',{type:'task_started',turn_id:'old'}),token(2,2),
  event('response_item',{type:'function_call',call_id:'old',name:'read',arguments:'{}'}),
  event('event_msg',{type:'task_started',turn_id:'t1'}),event('turn_context',{turn_id:'t1',cwd:'/task'}),
  event('event_msg',{type:'user_message',message:'task prompt'}),
  event('response_item',{type:'function_call',call_id:'read',name:'read',arguments:'{"path":"a"}'}),
  event('response_item',{type:'function_call_output',call_id:'read',output:'content'}),
  event('response_item',{type:'function_call',call_id:'bash',name:'bash',arguments:'{"command":"cat a"}'}),
  event('response_item',{type:'function_call',call_id:'exec',name:'exec_command',arguments:'{}'}),
  event('response_item',{type:'custom_tool_call',call_id:'write',name:'write',input:'content'}),
  event('response_item',{type:'tool_search_call',call_id:'search',id:'search',execution:'client',status:'completed',arguments:{query:'browser'}}),
  event('response_item',{type:'tool_search_output',call_id:'search',tools:[]}),token(3),token(3),token(4),
  event('event_msg',{type:'task_complete',turn_id:'t1',duration_ms:12345,started_at:10,completed_at:99}),
];}
const bytes=rows=>Buffer.from(rows.map(JSON.stringify).join('\n')+'\n');
test('rollout keeps real names, includes native tool search, excludes results and prior turns',()=>{
  const r=analyzeRollout(bytes(fixture()),state);
  assert.deepEqual(r.tool_counts.by_tool,{read:1,bash:1,exec_command:1,write:1,tool_search:1});
  assert.equal(r.tool_counts.total,5);assert.equal(r.metrics.requests.request_count.value,2);
  assert.equal(r.usage_reconciliation.repeated_snapshots,1);assert.equal(r.metrics.requests.request_attempt_count.value,null);
  assert.equal(r.usage_reconciliation.summed_usage.total_tokens,24);
  assert.equal(r.metrics.usage.input_tokens.value,20);
  assert.equal(r.metrics.usage.cache_read_input_tokens.value,8);
  assert.equal(r.metrics.usage.output_tokens.value,4);
  assert.equal(r.metrics.usage.reasoning_output_tokens.value,2);
  assert.equal(r.metrics.usage.total_tokens.value,24);
  assert.equal(r.metrics.usage.cache_creation_input_tokens.value,null);
  assert.equal(r.metrics.timing.agent_duration_seconds.value,12.345);
  assert.equal(r.metrics.timing.duration_seconds,undefined);
});
test('rollout deduplicates exact call replays but rejects same ID with different name/arguments',()=>{
  const rows=fixture();rows.splice(9,0,structuredClone(rows[7]));assert.equal(analyzeRollout(bytes(rows),state).tool_counts.total,5);
  rows[9].payload.name='write';assert.throws(()=>analyzeRollout(bytes(rows),state),/CALL_ID_CONFLICT/);
});
for(const [label,change,code] of [
  ['session',r=>r[0].payload.id='other',/SESSION_MISMATCH/],
  ['cwd',r=>r[5].payload.cwd='/other',/CWD_MISMATCH/],
  ['prompt',r=>r[6].payload.message='another task',/PROMPT_MISMATCH/],
  ['turn',r=>r[7].payload.internal_chat_message_metadata_passthrough={turn_id:'other'},/ITEM_TURN_MISMATCH/],
  ['terminal',r=>r.pop(),/NOT_TERMINAL/],
  ['unknown builtin',r=>r[7].payload.type='new_provider_call',/TYPE_UNSUPPORTED/],
])test('rollout rejects '+label+' drift',()=>{const rows=fixture();change(rows);assert.throws(()=>analyzeRollout(bytes(rows),state),code);});
test('unreconciled usage does not publish a complete request total',()=>{
  const rows=fixture();rows[16]=token(5);const r=analyzeRollout(bytes(rows),state);
  assert.equal(r.metrics.requests.request_count.value,null);assert.equal(r.collection.known_subtotals.request_count,2);
  assert.equal(r.tool_counts.total,5);
  assert.equal(r.metrics.usage.total_tokens.value,null);
  assert.equal(r.collection.known_subtotals.total_tokens,24);
  assert.equal(r.metrics.timing.agent_duration_seconds.value,12.345);
});
const empty=()=>event('event_msg',{type:'token_count',info:null});
const retry=()=>event('event_msg',{type:'stream_error',message:'Reconnecting... 1/5'});
function withUsage(...rows){
  const original=fixture();
  return bytes([...original.slice(0,14),...rows,original.at(-1)]);
}
test('reconnect markers do not count as model replies or discard the subsequent usage',()=>{
  const raw=withUsage(empty(),retry(),empty(),retry(),token(3),token(3),retry(),token(4));
  const r=analyzeRollout(raw,state);
  assert.equal(r.usage_reconciliation.reconciled,true);
  assert.deepEqual(r.usage_reconciliation.empty_reconnect_lines,[15,17]);
  assert.deepEqual(r.usage_reconciliation.reconnect_lines,[16,18,21]);
  assert.deepEqual(r.usage_reconciliation.source_lines,[19,22]);
  assert.equal(r.usage_reconciliation.repeated_snapshots,1);
  assert.equal(r.metrics.requests.request_count.value,2);
  assert.equal(r.metrics.usage.total_tokens.value,24);
  assert.deepEqual(r.collection.coverage.total_tokens,{known:2,total:2,unit:'model-usage-advance'});
  assert.deepEqual(r.collection.known_subtotals,{});
  assert.deepEqual(r.collection.warnings,[]);
  for(const profileVersion of [1,2]){
    const old=analyzeRollout(raw,state,{profileVersion});
    assert.equal(old.usage_reconciliation.reconciled,false);
    assert.equal(old.usage_reconciliation.reconnect_lines,undefined);
  }
});
test('a reconnect between responses preserves both advances',()=>{
  const r=analyzeRollout(withUsage(token(3),empty(),retry(),token(4)),state);
  assert.equal(r.metrics.usage.input_tokens.value,20);
  assert.equal(r.metrics.usage.output_tokens.value,4);
  assert.equal(r.metrics.usage.cache_read_input_tokens.value,8);
  assert.equal(r.metrics.requests.request_count.value,2);
  assert.equal(r.metrics.requests.request_attempt_count.value,null);
});
test('missing or inconsistent usage stays incomplete without a matching reconnect and recovery',()=>{
  for(const rows of [
    [empty(),token(3)],
    [empty(),retry()],
    [token(3),empty(),retry(),token(3)],
    [empty(),event('event_msg',{type:'stream_error',message:'fatal'}),token(3)],
    [empty(),event('event_msg',{type:'stream_error',message:'Reconnecting... 1/5',turn_id:'other'}),token(3)],
    [empty(),event('response_item',{type:'message'}),retry(),token(3)],
    [empty(),retry(),token(4)],
    [empty(),retry(),token(3),empty()],
    [event('event_msg',{type:'token_count',info:{last_token_usage:usage(1)}}),retry(),token(3)],
  ]){
    const r=analyzeRollout(withUsage(...rows),state);
    assert.equal(r.metrics.usage.total_tokens.value,null);
    assert.equal(r.metrics.requests.request_count.value,null);
    assert.ok(r.collection.warnings.includes('ROLLOUT_USAGE_UNRECONCILED_OR_ABSENT'));
  }
  assert.throws(()=>analyzeRollout(withUsage(token(3),empty(),retry(),token(2)),state),/USAGE_RESET/);
});
test('failed native terminal retains tool call intents without inventing successes',()=>{
  const rows=fixture();rows[17]=event('event_msg',{type:'error',message:'native turn failed'});
  assert.equal(analyzeRollout(bytes(rows),{...state,phase:'FAILED'}).tool_counts.total,5);
  assert.equal(analyzeRollout(bytes(rows),{...state,phase:'FAILED'}).metrics.timing.agent_duration_seconds.value,null);
});
test('native completion duration also applies to a bound failed turn without changing its status',()=>{
  const failed={...state,phase:'FAILED'};
  assert.equal(analyzeRollout(bytes(fixture()),failed).metrics.timing.agent_duration_seconds.value,12.345);
  assert.equal(failed.phase,'FAILED');
});
test('native timing keeps zero, rejects negative/ambiguous values and never subtracts rounded clocks',()=>{
  const rows=fixture();rows[17].payload.duration_ms=0;
  assert.equal(analyzeRollout(bytes(rows),state).metrics.timing.agent_duration_seconds.value,0);
  delete rows[17].payload.duration_ms;
  assert.equal(analyzeRollout(bytes(rows),state).metrics.timing.agent_duration_seconds.value,null);
  rows[17].payload.duration_ms=-1;assert.throws(()=>analyzeRollout(bytes(rows),state),/DURATION_INVALID/);
  rows[17].payload.duration_ms=12;rows.push(event('event_msg',{type:'task_complete',turn_id:'t1',duration_ms:13}));
  assert.throws(()=>analyzeRollout(bytes(rows),state),/DURATION_AMBIGUOUS/);
});
test('old rollout supplement profile remains an exact tools/requests-only projection',()=>{
  const r=analyzeRollout(bytes(fixture()),state,{profileVersion:1});
  assert.equal(r.metrics.usage,undefined);assert.equal(r.metrics.timing,undefined);
  assert.equal(r.profile_version,undefined);assert.equal(r.collection.metric_sources,undefined);
  assert.equal(r.metrics.requests.request_count.value,2);
});
test('immutable rollout supplement recomputes and rejects raw/summary tampering',async()=>{
  const root=await mkdtemp(join(tmpdir(),'astron-rollout-test-'));
  try{
    const ep=join(root,'execution.json'),sp=join(root,'state.json'),rp=join(root,'rollout.jsonl'),out=join(root,'supplement');
    await writeFile(ep,JSON.stringify(state));await writeFile(sp,JSON.stringify(state));await writeFile(rp,bytes(fixture()));
    const r=await createRolloutSupplement({executionRecord:ep,stateFile:sp,rolloutFile:rp,outputDir:out});assert.equal(r.tool_counts.total,5);
    assert.equal((await verifyRolloutSupplement({directory:out,executionRecord:ep})).status,'PASS');
    const linked=join(root,'linked-rollout.mjs');
    await symlink(fileURLToPath(new URL('../../tools/report/e2e-shared/general-resource-supplements/astronstudio-rollout.mjs',import.meta.url)),linked);
    const cli=JSON.parse(execFileSync(process.execPath,[linked,'verify','--directory',out,'--execution-record',ep],{encoding:'utf8'}));
    assert.equal(cli.status,'PASS');assert.equal(cli.metrics.profile_version,3);
    await assert.rejects(createRolloutSupplement({executionRecord:ep,stateFile:sp,rolloutFile:rp,outputDir:out}),/EXISTS/);
    const native=join(out,'raw/astronstudio-rollout.jsonl');await writeFile(native,(await readFile(native)).toString().replace('"read"','"edit"'));
    await assert.rejects(verifyRolloutSupplement({directory:out,executionRecord:ep}),/SHA_MISMATCH/);
  }finally{await rm(root,{recursive:true,force:true});}
});
