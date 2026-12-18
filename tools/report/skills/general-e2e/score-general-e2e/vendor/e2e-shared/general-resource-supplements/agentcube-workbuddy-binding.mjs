import { createHash } from 'node:crypto';
import { win32, resolve, relative, isAbsolute } from 'node:path';
import { readFile, lstat } from 'node:fs/promises';
import { createNativeResourceMetricParsers } from '../resource-metrics/native-parsers.mjs';
const sha=b=>createHash('sha256').update(b).digest('hex');
const ensure=(ok,code)=>{if(!ok)throw Error(code)};
const textOf=v=>typeof v==='string'?v:Array.isArray(v)?v.filter(x=>['text','input_text','output_text'].includes(x.type)).map(x=>x.text||'').join(''):'';
const pathEqual=(a,b)=>typeof a==='string'&&typeof b==='string'&&win32.normalize(a).toLowerCase()===win32.normalize(b).toLowerCase();
const time=v=>typeof v==='number'?new Date(v).toISOString():typeof v==='string'&&!Number.isNaN(Date.parse(v))?new Date(v).toISOString():null;
const modelKey=v=>String(v||'').trim().toLowerCase().replace(/[ _]/g,'-');
export const ADAPTER='agentcube-workbuddy-native';

function systemTeammateMessage(row) {
  const provider = row.providerData;
  return row.type === 'message' && row.role === 'user' && row.id
    && provider?.agent === 'cli' && provider.startsNewUserRequest !== true
    && provider.teammateMessage?.from === 'system'
    && /^<teammate-message teammate_id="system"(?:\s+[^<>]*)?>[\s\S]*<\/teammate-message>\s*$/.test(textOf(row.content));
}

function splitUserQuery(user, query) {
  // A fresh desktop submission may carry the environment and clock as
  // separate input blocks. Only the last block may contain task text.
  const {content, providerData} = user;
  if (providerData?.agent !== 'cli' || providerData.startsNewUserRequest !== true
      || !providerData.conversationRequestId || !Array.isArray(content) || content.length !== 3
      || !content.every(block => block?.type === 'input_text' && typeof block.text === 'string')) return false;
  return content[2].text === query && ['user-context', 'additional-data'].every((role, index) => {
    const text = content[index].text;
    return text.startsWith(`<system-reminder data-role="${role}">`)
      && text.endsWith('</system-reminder>') && text.indexOf('</system-reminder>') === text.lastIndexOf('</system-reminder>')
      && !text.includes('<user_query>');
  });
}

function bindPrompt(user, prompt, product) {
  const nativePrompt = textOf(user.content);
  const wrappers = [...nativePrompt.matchAll(/<user_query>([\s\S]*?)<\/user_query>/g)];
  const wrapped = wrappers.length === 1 && nativePrompt.trimEnd().endsWith('</user_query>');
  const actual = wrapped ? wrappers[0][1] : nativePrompt;
  const normalize = text => text.replace(/\r\n/g, '\n').trim();
  const expected = normalize(prompt);
  const observed = normalize(actual);
  let kind = 'workbuddy-user-query';
  let droppedLinefeeds;
  if (observed !== expected) {
    // These versions collapse consecutive linefeeds in the native input-text
    // block. Preserve all other characters and nonempty line boundaries.
    const sections = expected.split(/\n+任务：\n+/);
    const legacyInlineContext = product.product_version === '5.9.3'
      && sections.length === 2 && sections[0].startsWith('工作区公开指令（AGENTS.md）：\n')
      && sections[1] && !/[\r\n]/.test(sections[1]);
    const singleBlock = (legacyInlineContext || product.product_version === '5.12.2')
      && Array.isArray(user.content) && user.content.length === 1 && user.content[0].type === 'input_text'
      && nativePrompt.startsWith('<system-reminder data-role="user-context">');
    const collapsed = wrapped && (singleBlock || splitUserQuery(user, wrappers[0][0]))
      && expected.replace(/\n{2,}/g, '\n') === observed;
    ensure(collapsed, 'WORKBUDDY_PROMPT_MISMATCH');
    kind = legacyInlineContext ? 'workbuddy-user-query-inline-context-blank-lines-collapsed'
      : 'workbuddy-user-query-blank-lines-collapsed';
    droppedLinefeeds = expected.length - observed.length;
  }
  return {kind, native_message_sha256: sha(Buffer.from(nativePrompt)),
    decoded_text_sha256: sha(Buffer.from(actual)),
    ...(droppedLinefeeds === undefined ? {} : {dropped_linefeeds: droppedLinefeeds})};
}

// WorkBuddy can append a notification turn after the task has ended. Bind it
// back to an actual background launch, never to a matching phrase alone.
function backgroundReceipt(row, launches, notified) {
  const pd = row.providerData;
  const block = row.content?.[0];
  if (row.role !== 'user' || pd?.agent !== 'cli' || pd.isMeta !== true || pd.backgroundTaskNotification !== true
      || pd.__codebuddyInteractionType !== 'notification' || pd.startsNewUserRequest === true
      || !Array.isArray(row.content) || row.content.length !== 1 || block?.type !== 'input_text'
      || typeof block.text !== 'string') return false;
  const ids = /^<task-notification>\s*<task-id>([\w-]+)<\/task-id>\s*<tool-use-id>([\w-]+)<\/tool-use-id>\s*<status>completed<\/status>/.exec(block.text);
  if (!ids || !block.text.includes('</task-notification>') || block.text.includes('<user_query>')) return false;
  const [, task, call] = ids;
  if (notified.has(task) || launches.get(call) !== task) return false;
  notified.add(task);
  return true;
}

function backgroundBoundary(rows, user, cwd) {
  const ok = condition => ensure(condition, 'WORKBUDDY_NATIVE_REQUEST_AMBIGUOUS');
  const root = user.providerData?.conversationRequestId;
  const ends = rows.filter(({value}) => value.type === 'acp-terminal-state');
  ok(root && user.providerData.startsNewUserRequest === true && ends.length === 1);
  const {value: end, line} = ends[0];
  ok(end.requestId === root && end.rootRequestId === root && !end.error && end.stopReason === 'end_turn'
    && pathEqual(end.cwd, cwd) && (!end.sessionId || end.sessionId === user.sessionId));
  const bash = new Set(), launches = new Map(), notified = new Set(), pending = new Set();
  let parent, notificationRequest;
  for (const {value: r, line: n} of rows) {
    const pd = r.providerData;
    const id = pd?.conversationRequestId;
    if (n < line) {
      ok(!id || id === root);
      if (r.type === 'function_call' && r.name === 'Bash' && id === root) bash.add(r.callId);
      if (r.type === 'function_call_result' && r.name === 'Bash' && r.status === 'completed'
          && !r.isError && id === root && bash.has(r.callId)) {
        const launched = /^Status: Running in background with task_id: ([\w-]+)(?:\r?\n|$)/;
        const task = launched.exec(pd.toolResult?.content)?.[1];
        if (task && pd.toolResult.terminalId && launched.exec(r.output?.text)?.[1] === task) {
          launches.set(r.callId, task);
        }
      }
      if (r.type === 'message' && r.role === 'assistant') parent = r.status === 'completed' && id === root && r.id;
      if (r.type === 'function_call') parent = null;
      continue;
    }
    if (n === line) {
      ok(parent && end.parentId === parent);
      continue;
    }
    if (['context-usage', 'file-history-snapshot'].includes(r.type) && !id) {
      ok((!r.sessionId || r.sessionId === user.sessionId) && (!r.cwd || pathEqual(r.cwd, cwd)));
      continue;
    }
    ok(typeof id === 'string' && id && id !== root && r.id && r.parentId === parent
      && r.sessionId === user.sessionId && pathEqual(r.cwd, cwd)
      && pd.agent === 'cli' && pd.startsNewUserRequest !== true && !r.error);
    parent = r.id;
    if (r.type === 'message' && r.role === 'user') {
      ok(backgroundReceipt(r, launches, notified));
      notificationRequest ??= id;
    }
    ok(id === notificationRequest);
    if (r.type === 'function_call') {
      let args = r.arguments;
      if (typeof args === 'string') {
        try { args = JSON.parse(args); } catch { ok(false); }
      }
      ok(r.name === 'TaskOutput' && notified.has(args?.task_id));
      pending.add(r.callId);
    } else if (r.type === 'function_call_result') {
      ok(r.name === 'TaskOutput' && pending.delete(r.callId || r.toolCallId));
    } else {
      ok(r.type === 'reasoning' || (r.type === 'message'
        && (r.role === 'user' || (r.role === 'assistant' && r.status === 'completed'))));
    }
  }
  ok(notified.size && pending.size === 0);
  return line;
}

// A spawn receipt acknowledges delegation, not a completed background job.
// Require a native acknowledgement tied to this exact call and a later parent reply.
function verifyBackground(rows, session) {
  const calls = new Map(), active = new Map();
  let needsReply = false;
  for (const {value:r} of rows) {
    const pd = r.providerData || {};
    const bound = r.sessionId === session.session_id && pd.conversationRequestId === session.turn_id
      && pathEqual(r.cwd,session.cwd);
    if (r.type === 'function_call' && ['Agent','TaskOutput'].includes(r.name)) {
      let args = r.arguments;
      if (typeof args === 'string') { try { args = JSON.parse(args); } catch { args = {}; } }
      calls.set(r.callId, {name:r.name,args,bound});
    }
    const id = r.callId || r.toolCallId, parent = calls.get(id);
    const sub = pd.toolResult?.subAgent, d = sub?.descriptor;
    if (r.type === 'function_call_result' && (d?.mode === 'background'
        || (parent?.name === 'Agent' && parent.args?.run_in_background === true))) {
      ensure(bound && parent?.bound && parent.name === 'Agent' && (!r.name || r.name === 'Agent')
        && (!r.callId || !r.toolCallId || r.callId === r.toolCallId)
        && (r.isError || ['completed','failed','cancelled','canceled'].includes(r.status)),
        'WORKBUDDY_BACKGROUND_UNBOUND');
    }
    if (!bound) continue;
    if (r.type === 'message' && r.role === 'assistant' && r.status === 'completed'
        && textOf(r.content).trim()) needsReply = false;
    if (r.type === 'message' && r.role === 'user' && pd.isMeta === true
        && pd.backgroundTaskNotification === true && pd.__codebuddyInteractionType === 'notification'
        && pd.agent === 'cli' && pd.startsNewUserRequest !== true && r.content?.length === 1
        && r.content[0]?.type === 'input_text') {
      const text = textOf(r.content);
      const m = /^<task-notification>\s*<task-id>([\w.-]+)<\/task-id>\s*<tool-use-id>([\w.-]+)<\/tool-use-id>\s*<status>(completed|failed|cancelled|canceled)<\/status>/.exec(text);
      if (m && active.get(m[1]) === m[2] && !text.includes('<user_query>') && text.trimEnd().endsWith('</task-notification>')) {
        active.delete(m[1]); needsReply = true;
      }
    }
    if (r.type !== 'function_call_result' || r.status !== 'completed' || r.isError || !parent?.bound) continue;
    const {name,args} = parent;
    if (name === 'Agent' && (args?.run_in_background === true || d?.mode === 'background')) {
      const sid = sub?.sessionId;
      ensure(typeof sid === 'string' && /^agent-[\w.-]+$/.test(sid) && !active.has(sid)
        && (!d || (d.parentToolCallId === id && d.sessionId === sid && d.parentSessionId === session.session_id
          && d.rootSessionId === session.session_id && d.rootRequestId === session.turn_id)), 'WORKBUDDY_BACKGROUND_UNBOUND');
      active.set(sid,id);
    }
    if (name === 'TaskOutput' && active.has(args?.task_id)) {
      ensure((!r.name || r.name === name) && (!r.callId || !r.toolCallId || r.callId === r.toolCallId),
        'WORKBUDDY_BACKGROUND_UNBOUND');
      const status = /^Task ID: ([\w.-]+)\r?\nStatus: (completed|succeeded|failed|cancelled|canceled)(?:\r?\n|$)/.exec(r.output?.text ?? r.output);
      if (status && status[1] === args.task_id) { active.delete(status[1]); needsReply = true; }
    }
  }
  ensure(active.size === 0 && !needsReply, 'WORKBUDDY_BACKGROUND_PENDING');
}

export function analyzeWorkBuddy(bytes, input) {
  return analyzePrimary(bytes, input, false);
}

// Delivery-only review. Never upgrades a timeout to a completed controller report.
export function reviewWorkBuddyDelivery(bytes, input) {
  const binding = analyzePrimary(bytes, input, true);
  const rows = sdkRows(bytes);
  const {session, terminal_line:line} = binding;
  const terminal = rows.filter(r=>r.type==='acp-terminal-state');
  const end = terminal[0], final = rows[line-1];
  const start = Date.parse(input.diagnostics.task_timing?.submitted_at);
  const timeout = input.diagnostics.task_timing?.timeout_sec;
  ensure(terminal.length === 1 && end.stopReason === 'end_turn' && !end.error
    && end.requestId === session.turn_id && end.rootRequestId === session.turn_id
    && final?.id && end.parentId === final.id && final.role === 'assistant' && final.status === 'completed'
    && final.providerData?.conversationRequestId === session.turn_id
    && Number.isFinite(start) && Number.isFinite(timeout) && timeout > 0
    && start >= Date.parse(input.report.accepted_at) && rows[binding.user_line-1].timestamp >= start
    && final.timestamp >= start && final.timestamp <= end.timestamp
    && end.timestamp <= start + timeout*1000 && end.timestamp <= Date.parse(input.report.finished_at)
    && rows.slice(rows.indexOf(end)+1).every(r=>['context-usage','model-usage','session-meta'].includes(r.type)),
    'WORKBUDDY_REVIEW_TERMINAL_UNVERIFIED');
  const pending = new Map(), interrupted = new Set();
  for (const r of rows) {
    if (r.type === 'function_call') pending.set(r.callId,r);
    if (r.type === 'function_call_result') {
      const id = r.callId || r.toolCallId;
      ensure(pending.has(id) && (!r.name || pending.get(id).name === r.name)
        && !(r.callId && r.toolCallId && r.callId !== r.toolCallId), 'WORKBUDDY_REVIEW_TOOL_MISMATCH');
      pending.delete(id);
    }
    if (r.type==='message' && r.role==='user' && r.providerData?.isCompactInternal === true
        && (r.providerData.rootRequestId ?? session.turn_id) === session.turn_id) {
      for (const [id, call] of pending) {
        if(call.name === 'ToolSearch' && call.providerData?.conversationRequestId === session.turn_id
          && call.timestamp <= r.timestamp && r.timestamp < final.timestamp) interrupted.add(id);
      }
    }
  }
  ensure(pending.size > 0 && [...pending.keys()].every(id=>interrupted.has(id))
    && same(binding.missing,['native-tool-trajectory-incomplete']), 'WORKBUDDY_REVIEW_UNSAFE_TOOL_GAP');
  return {...binding, interrupted_tool_calls: [...pending.keys()], scoring_allowed:false};
}

function analyzePrimary(bytes, input, review) {
  const {identity,prompt,guest_cwd:cwd,requested_model:model,requested_max_mode:maxMode=false,report,product_report:product}=input;
  if (review) {
    const timedOut = report?.status === 'task_timeout' && report.completion_signal === 'product_state:timeout';
    const interrupted = report?.status === 'product_error'
      && report.completion_signal === 'product_event:driver.error'
      && input.diagnostics?.failure?.message?.startsWith('WORKBUDDY_DELIVERY_REVIEW_REQUIRED:')
      && input.diagnostics.blocked?.reason === 'unresolved_end_turn';
    ensure(report?.schema_version === 2 && (timedOut || interrupted)
      && input.diagnostics?.failure?.stage === 'wait_task_completion' && !product, 'WORKBUDDY_REVIEW_NOT_TIMEOUT');
  } else {
    ensure(report?.schema_version===2&&report.status==='completed','WORKBUDDY_CONTROLLER_TERMINAL_UNVERIFIED');
    ensure(product?.product_report===true&&pathEqual(product.workflow?.workspace,cwd)&&product.workflow.model===model,'WORKBUDDY_WORKSPACE_OR_MODEL_SELECTION_MISMATCH');
  }
  const rows=bytes.toString('utf8').replace(/^\uFEFF/,'').split(/\r?\n/).map((line,i)=>({line:i+1,text:line})).filter(x=>x.text.trim()).map(x=>({line:x.line,value:JSON.parse(x.text)}));
  const messages=rows.filter(x=>x.value.type==='message'&&['user','assistant'].includes(x.value.role));
  const users=messages.filter(x=>x.value.role==='user'&&!x.value.providerData?.isMeta&&!x.value.providerData?.isCompactInternal
    &&!systemTeammateMessage(x.value));
  ensure(users.length===1,'WORKBUDDY_SINGLE_TASK_BINDING_AMBIGUOUS');
  const user=users[0].value;
  const promptTransport=bindPrompt(user,prompt,review ? input.diagnostics : product);
  const scoped=rows.filter(x=>['message','function_call','function_call_result','model-usage'].includes(x.value.type));
  const sessions=new Set(scoped.map(x=>x.value.sessionId).filter(Boolean));
  ensure(sessions.size===1&&scoped.filter(x=>x.value.type!=='model-usage').every(x=>x.value.sessionId&&pathEqual(x.value.cwd,cwd)),'WORKBUDDY_NATIVE_IDENTITY_MISMATCH');
  for(const {value:r} of scoped.filter(x=>x.value.type==='model-usage')){
    const baggage=new Map(String(r._meta?.baggage||'').split(',').filter(Boolean).map(part=>{const at=part.indexOf('=');return [part.slice(0,at).trim(),decodeURIComponent(part.slice(at+1).trim())]}));
    ensure(pathEqual(r.cwd,cwd)&&(r.sessionId===[...sessions][0]||baggage.get('codebuddy.session_id')===[...sessions][0]),'WORKBUDDY_USAGE_SESSION_MISMATCH');
  }
  const requestIds=new Set(scoped.map(x=>x.value.providerData?.conversationRequestId).filter(Boolean));
  const boundary = requestIds.size > 1 ? backgroundBoundary(rows, user, cwd) : Infinity;
  ensure(requestIds.size,'WORKBUDDY_NATIVE_REQUEST_AMBIGUOUS');
  const session={session_id:[...sessions][0],turn_id:user.providerData?.conversationRequestId || [...requestIds][0],thread_id:null,cwd:user.cwd,lifecycle_generation:null};
  verifyBackground(rows,session);
  const modelNames=new Set(scoped.map(x=>x.value.providerData?.requestModelName||x.value.providerData?.model).filter(Boolean));
  ensure(modelNames.size===1,'WORKBUDDY_NATIVE_MODEL_AMBIGUOUS');const actualModel=[...modelNames][0];
  if(!['auto','极致'].includes(modelKey(model)))ensure(modelKey(actualModel)===modelKey(model),'WORKBUDDY_TESTED_MODEL_MISMATCH');
  const effort = input.requested_effort === 'none' ? null : input.requested_effort ?? null;
  if (effort !== null) {
    ensure(product?.workflow?.reasoning === effort && product.workflow.actual_reasoning === effort
      && product.workflow.reasoning_verified === true, 'WORKBUDDY_REASONING_UNVERIFIED');
  }
  // Max is an independent product switch.
  const diagnostics=input.diagnostics;
  ensure(diagnostics?.max_mode===maxMode&&diagnostics.model===model&&pathEqual(diagnostics.workspace,cwd),'WORKBUDDY_MAX_MODE_UNVERIFIED');
  let terminal=null;
  for(const row of rows){const r=row.value;if(row.line<users[0].line||row.line>boundary)continue;
    if(['finish','task_finished','task-completed'].includes(r.type))terminal=row;
    else if(r.type==='function_call')terminal=null;
    else if(r.type==='message'&&r.role==='assistant'&&r.status==='completed')terminal=row;
  }
  ensure(terminal,'WORKBUDDY_NATIVE_TERMINAL_MISSING');
  const assistants=messages.filter(x=>x.value.role==='assistant'&&x.line>users[0].line&&x.line<boundary);
  const final=assistants.at(-1);ensure(final&&textOf(final.value.content).trim(),'WORKBUDDY_NATIVE_FINAL_MISSING');
  const events=[],calls=new Map(),results=new Map(),missing=[];let filtered=0;
  const rawName='raw/'+input.raw_name;
  function emit(row,type,extra){events.push({schema_id:'urn:wildclawbench:schema:general-e2e:transcript-event:v1',schema_version:1,identity,event_id:'native-L'+row.line,sequence:events.length,occurred_at:time(row.value.timestamp),type,source:{adapter:ADAPTER,raw_ref:rawName+'#L'+row.line,redacted:false},...extra})}
  for(const row of rows){const r=row.value;
    if(row.line>boundary && r.type==='message'){
      // Keep notifications and their replies auditable without introducing
      // another user prompt or replacing the answer shown to the judge.
      emit(row,'status',{content:'workbuddy_background_'+r.role,native_status:r});
    }else if(systemTeammateMessage(r)){
      ensure(r.sessionId===session.session_id&&r.providerData.conversationRequestId===session.turn_id,
        'WORKBUDDY_TEAMMATE_MESSAGE_UNBOUND');
      emit(row,'status',{content:'workbuddy_system_teammate_message',native_status:r});
    }else if(r.type==='message'&&r.role==='user'&&r.providerData?.isCompactInternal===true){
      ensure(r.id&&r.providerData.agent==='cli'&&r.providerData.skipRun===false&&r.providerData.startsNewUserRequest!==true&&r.providerData.conversationRequestId===session.turn_id,'WORKBUDDY_COMPACTION_BINDING_INVALID');
      emit(row,'status',{content:'client_compaction_context',native_status:r});
    }else if(r.type==='message'&&['user','assistant'].includes(r.role))emit(row,r.role==='user'?'user_message':'assistant_message',{role:r.role,content:textOf(r.content)});
    else if(r.type==='function_call'){
      ensure(typeof r.callId==='string'&&r.callId&&typeof r.name==='string'&&r.name&&!calls.has(r.callId),'WORKBUDDY_NATIVE_CALL_DUPLICATE');let args=r.arguments;
      if(typeof args==='string'){try{args=JSON.parse(args)}catch{}}
      calls.set(r.callId,{call_id:r.callId,call_sequence:events.length});emit(row,'tool_call',{tool:{call_id:r.callId,name:r.name,arguments:args}});
    }else if(r.type==='function_call_result'){
      const id=r.callId||r.toolCallId;ensure(id&&!results.has(id),'WORKBUDDY_NATIVE_RESULT_DUPLICATE');results.set(id,events.length);
      emit(row,'tool_result',{tool:{call_id:id,result:r.content??r.output??r.result,status:r.isError?'error':'unknown'},content:textOf(r.content??r.output??r.result)});
    }else if(r.type==='model-usage')emit(row,'usage',{usage:r.providerData?.usage});
    else if(['finish','task_finished','task-completed'].includes(r.type))emit(row,'status',{content:r.type,native_status:r});
    else filtered++;
  }
  if([...calls.keys()].some(id=>results.has(id)&&results.get(id)<calls.get(id).call_sequence))missing.push('native-tool-order-invalid');
  if([...calls.keys()].some(id=>!results.has(id))||[...results.keys()].some(id=>!calls.has(id)))missing.push('native-tool-trajectory-incomplete');
  // This profile binds a fresh AgentCube task directly to its primary raw log;
  // it does not pretend that a desktop runtime snapshot was observed.
  const metricRows=rows.map(({value})=>{
    const r=structuredClone(value),pd=r.providerData;if(!pd?.messageId)return r;
    const raw=pd.rawUsage,usage=pd.usage;
    if(!raw){delete pd.usage;return r;}
    const normalized = (review ? input.diagnostics : product).product_version === '5.12.2' && !('prompt_tokens' in raw) && 'inputTokens' in raw;
    const inputTokens = normalized ? raw.inputTokens : raw.prompt_tokens;
    const outputTokens = normalized ? raw.outputTokens : raw.completion_tokens;
    const totalTokens = normalized ? raw.totalTokens : raw.total_tokens;
    ensure([inputTokens, outputTokens, totalTokens].every(v => Number.isSafeInteger(v) && v >= 0)
      && totalTokens === inputTokens + outputTokens, 'WORKBUDDY_RAW_USAGE_INVALID');
    if (usage) ensure(usage.inputTokens === inputTokens && usage.outputTokens === outputTokens
      && usage.totalTokens === totalTokens, 'WORKBUDDY_RAW_USAGE_MISMATCH');
    if (normalized && totalTokens === 0) {
      // The custom provider adapter writes zero-filled counters when usage
      // was absent from the streamed response.
      delete pd.usage;
      return r;
    }
    const cache = (normalized ? raw.inputTokensDetails : raw.prompt_tokens_details)?.cached_tokens;
    const reasoning = (normalized ? raw.outputTokensDetails : raw.completion_tokens_details)?.reasoning_tokens;
    pd.usage = {requests: 1, inputTokens, outputTokens, totalTokens,
      ...(cache != null ? {inputTokensDetails: [{cached_tokens: cache}]} : {}),
      ...(reasoning != null ? {outputTokensDetails: [{reasoning_tokens: reasoning}]} : {})};
    return r;
  });
  const parsed=createNativeResourceMetricParsers({schemaVersion:'wildclawbench.agentcube-workbuddy-resource/v1',version:'0.1.0',scope:'bound-primary-conversation',excludedScope:['unobserved-http-retries','unlinked-child-agents']}).parseWorkBuddy(metricRows.filter(r=>!systemTeammateMessage(r)&&!(r.type==='message'&&r.role==='user'&&r.providerData?.isCompactInternal===true)));
  const fields={usage:{},requests:{},tools:{}};for(const [group,keys] of Object.entries({usage:['input_tokens','output_tokens','total_tokens','cache_read_input_tokens','cache_creation_input_tokens','reasoning_output_tokens'],requests:['request_count','request_attempt_count'],tools:['call_count']})){
    for(const key of keys){const value=(group==='tools'?parsed.tools:parsed.usage)[key]??null;fields[group][key]={value,status:value===null?'unavailable':parsed.collection.metrics[key]?.status||'observed',basis:parsed.collection.metrics[key]?.basis||'bound native WorkBuddy JSONL'};}
  }
  const started=time(user.timestamp),ended=time(terminal.value.timestamp);const duration=started&&ended?Date.parse(ended)-Date.parse(started):null;
  ensure(duration===null||duration>=0,'WORKBUDDY_NATIVE_CLOCK_INVALID');
  fields.timing={duration_seconds:{value:duration===null?null:duration/1000,status:duration===null?'unavailable':'observed',basis:'native bound user record to native terminal; excludes scoring'},agent_duration_seconds:{value:null,status:'unavailable',basis:'native request start clock is not supplied by JSONL'}};
  return {schema:'wildclawbench.agentcube-workbuddy-native-binding/v1',adapter:ADAPTER,identity,session,actual_model:actualModel,native_model:actualModel,reasoning_effort:effort,max_mode:maxMode,
    prompt_sha256:sha(Buffer.from(prompt)),prompt_transport:promptTransport,
    raw_sha256:sha(bytes),user_line:users[0].line,terminal_line:terminal.line,native_event_count:rows.length,filtered_native_event_count:filtered,events,calls:[...calls.values()].map(call=>({...call,result_sequence:results.get(call.call_id)??null})),missing,
    final_response:textOf(final.value.content),native_duration_ms:null,native_started_at:started,native_finished_at:ended,
    native_resources:{metrics:fields,collection:{coverage:{},known_subtotals:parsed.collection.known_subtotals||{},warnings:parsed.collection.warnings||[]}},
    controller_binding:{product_report:review ? null : Object.fromEntries(["schema_version","session_id","product_version","product_report","workflow","native_files"].filter(key=>key in product).map(key=>[key,product[key]])),diagnostics:Object.fromEntries(["completion_signal","workspace","model","mode","max_mode","answer_chars","answer_source"].filter(key=>key in diagnostics).map(key=>[key,diagnostics[key]])),report}};
}

const same=(a,b)=>JSON.stringify(stable(a))===JSON.stringify(stable(b));
function stable(v){return Array.isArray(v)?v.map(stable):v&&typeof v==='object'?Object.fromEntries(Object.keys(v).sort().map(k=>[k,stable(v[k])])):v}
const CHILD_PREFIX = 'raw/workbuddy-subagents/';
const CHILD_PROOF = 'bindings/workbuddy-agentcube-child-sdk.json';

function sdkRows(bytes) {
  return bytes.toString('utf8').replace(/^\uFEFF/, '').split(/\r?\n/).filter(line => line.trim()).map(JSON.parse);
}

function matchesSpawnedChild(args, result, root, first, name) {
  const tool = result.providerData?.toolResult;
  if (!tool || typeof args?.subagent_type !== 'string'
      || typeof args?.prompt !== 'string' || !args.prompt || !pathEqual(result.cwd, root.cwd)
      || result.sessionId !== root.session_id || result.providerData?.conversationRequestId !== root.turn_id) return false;
  const inline = tool.renderer?.type === 'team-member-spawned';
  const spawn = inline ? JSON.parse(tool.renderer.value) : null;
  const sub = tool.subAgent, descriptor = sub?.descriptor;
  const external = tool.renderer?.type === 'text' && typeof tool.renderer.value === 'string'
    && tool.renderer.value.startsWith('<persisted-output>') && descriptor?.version === 1
    && descriptor.mode === 'background' && descriptor.sessionId === sub.sessionId
    && descriptor.sessionId + '.jsonl' === name && descriptor.parentToolCallId === result.callId
    && descriptor.parentSessionId === root.session_id && descriptor.rootSessionId === root.session_id
    && descriptor.rootRequestId === root.turn_id && descriptor.role === args.subagent_type
    && descriptor.agentNickname === first.providerData.agent;
  const alias = first.providerData.agent;
  const prefix = args.subagent_type + '-';
  const wrapped = textOf(first.content).match(/^<teammate-message teammate_id="team-lead" summary="Initial task assignment for ([A-Za-z0-9_-]+)">\s*([\s\S]*?)\s*<\/teammate-message>\s*$/);
  return typeof alias === 'string' && alias.startsWith(prefix) && /^\d+$/.test(alias.slice(prefix.length))
    && (external || (spawn?.name === alias && spawn.teamName === '_auto_' + root.session_id
      && spawn.taskId + '.jsonl' === name && sub?.sessionId === spawn.taskId && spawn.prompt === args.prompt))
    && wrapped?.[1] === alias && wrapped[2] === args.prompt;
}

export function bindAgentCubeWorkBuddyChildren(primaryBytes, binding, sources) {
  const primary = sdkRows(primaryBytes);
  const parents = primary.filter(row => row.type === 'function_call' && row.name === 'Agent');
  const completed = new Map(primary.filter(row => row.type === 'function_call_result' && row.name === 'Agent'
    && row.status === 'completed').map(row => [row.callId, row]));
  const names = new Set(), sessions = new Set(), parentIds = new Set();
  const types = new Set(['session-meta', 'message', 'reasoning', 'function_call', 'function_call_result', 'model-usage']);
  return [...sources].sort((a, b) => a.name.localeCompare(b.name, 'en')).map(({ name, bytes }) => {
    ensure(/^agent-[A-Za-z0-9_-]+\.jsonl$/.test(name) && !names.has(name), 'WORKBUDDY_CHILD_FILENAME_INVALID');
    names.add(name);
    const rows = sdkRows(bytes);
    const users = rows.filter(row => row.type === 'message' && row.role === 'user'
      && !row.providerData?.isMeta && !row.providerData?.isCompactInternal);
    const first = users[0], child = first?.sessionId, request = first?.providerData?.conversationRequestId;
    const root = binding.session;
    ensure(child && child !== root.session_id && request && request !== root.turn_id && !sessions.has(child)
      && users.every(row => row.providerData?.rootRequestId === root.turn_id), 'WORKBUDDY_CHILD_REQUEST_UNBOUND');
    sessions.add(child);
    const terminals = rows.filter(row => row.type === 'acp-terminal-state');
    ensure(terminals.length <= 1 && rows.every(row => {
      if (row.type === 'acp-terminal-state') {
        // A child can end or be cancelled before the parent finishes. ACP
        // terminal envelopes identify the child by request and root IDs.
        return ['cancelled', 'end_turn'].includes(row.stopReason)
          && row.requestId === request && row.rootRequestId === root.turn_id
          && pathEqual(row.cwd, root.cwd) && (!row.sessionId || row.sessionId === child)
          && (!row.providerData?.conversationRequestId || row.providerData.conversationRequestId === request)
          && (!row.providerData?.rootRequestId || row.providerData.rootRequestId === root.turn_id);
      }
      return types.has(row.type) && (row.type === 'session-meta'
        || ((!row.cwd || pathEqual(row.cwd, root.cwd)) && (row.sessionId === child || row.type === 'model-usage')
          && (!row.providerData?.rootRequestId || row.providerData.rootRequestId === root.turn_id)));
    }), 'WORKBUDDY_CHILD_SCOPE_MISMATCH');
    const parentsForChild = parents.filter(row => {
      const result = completed.get(row.callId);
      if (!result) return false;
      try {
        const args = typeof row.arguments === 'string' ? JSON.parse(row.arguments) : row.arguments;
        return (args?.subagent_type === first.providerData.agent && args?.prompt === textOf(first.content))
          || matchesSpawnedChild(args, result, root, first, name);
      } catch {
        return false;
      }
    });
    ensure(parentsForChild.length === 1 && !parentIds.has(parentsForChild[0].callId), 'WORKBUDDY_CHILD_PARENT_CALL_UNBOUND');
    const parent = parentsForChild[0].callId;
    parentIds.add(parent);
    return { path: CHILD_PREFIX + name, sha256: sha(bytes), size: bytes.length, session_id: child,
      root_request_id: root.turn_id, request_id: request, parent_call_id: parent, event_count: rows.length };
  });
}

async function readInside(root,path){
  ensure(typeof path==='string'&&!path.includes('\\'),'WORKBUDDY_ARCHIVE_PATH_INVALID');const full=resolve(root,path),rel=relative(resolve(root),full);
  ensure(rel&&!rel.startsWith('..')&&!isAbsolute(rel),'WORKBUDDY_ARCHIVE_PATH_ESCAPE');
  let current=resolve(root);for(const part of rel.split('/')){current=resolve(current,part);ensure(!(await lstat(current)).isSymbolicLink(),'WORKBUDDY_ARCHIVE_LINK')}
  ensure((await lstat(full)).isFile(),'WORKBUDDY_ARCHIVE_FILE');return readFile(full);
}
export async function verifyAgentCubeWorkBuddy({unitRoot,traceRoot,index,stateBytes,record}){
 const state=JSON.parse(stateBytes),bound=state.native_binding;
 ensure(state.schema==='wildclawbench.agentcube-execution-proof/v1'&&state.unit?.harness==='workbuddy'&&state.unit?.backend==='agentcube'&&index.adapter?.id===ADAPTER,'WORKBUDDY_ARCHIVE_PROFILE');
 ensure(same(state.identity,index.identity)&&same(state.identity,record.identity)&&same(bound.identity,state.identity),'WORKBUDDY_ARCHIVE_IDENTITY');
 ensure(sha(await readInside(traceRoot,'bindings/execution-proof.json'))===sha(stateBytes),'WORKBUDDY_ARCHIVE_PROOF');
 ensure(index.raw_trace?.length===1,'WORKBUDDY_ARCHIVE_PRIMARY_TRACE');const ref=index.raw_trace[0],raw=await readInside(traceRoot,ref.path);
 ensure(sha(raw)===ref.sha256&&raw.length===ref.size,'WORKBUDDY_ARCHIVE_RAW_DRIFT');
 const prompt=(await readInside(unitRoot,`execution/tasks/${record.identity.task_id}/PROMPT.md`)).toString('utf8');
 const replay=analyzeWorkBuddy(raw,{identity:state.identity,prompt,guest_cwd:bound.session.cwd,requested_model:state.unit.model,requested_max_mode:state.unit.max_mode||false,
   requested_effort:state.unit.custom_model ? null : state.unit.reasoning_effort,report:state.report,...bound.controller_binding,raw_name:ref.path.split('/').at(-1)});
 ensure(!replay.missing.length&&same(replay.session,bound.session)&&replay.actual_model===bound.actual_model&&replay.max_mode===bound.max_mode&&replay.raw_sha256===bound.raw_sha256&&replay.prompt_sha256===state.prompt_sha256,'WORKBUDDY_ARCHIVE_BINDING');
 ensure(replay.reasoning_effort === (bound.reasoning_effort ?? null), 'WORKBUDDY_ARCHIVE_REASONING_DRIFT');
 ensure(same(replay.prompt_transport,bound.prompt_transport),'WORKBUDDY_ARCHIVE_PROMPT_TRANSPORT');
 const childProofs=(index.binding_evidence || []).filter(entry=>entry.path===CHILD_PROOF);
 const children=bound.linked_children || [];
 ensure(childProofs.length===(children.length?1:0),'WORKBUDDY_ARCHIVE_CHILD_SCOPE');
 if(children.length){
   const evidence=await readInside(traceRoot,CHILD_PROOF);
   ensure(sha(evidence)===childProofs[0].sha256&&evidence.length===childProofs[0].size,'WORKBUDDY_ARCHIVE_CHILD_PROOF_DRIFT');
   const proof=JSON.parse(evidence);
   ensure(proof.schema==='wildclawbench.agentcube-workbuddy-child-sdk/v1'
      &&proof.primary_sha256===ref.sha256&&same(proof.children,children),'WORKBUDDY_ARCHIVE_CHILD_REF');
   const sources=[];
   for(const child of children){
     sources.push({name:child.path.slice(CHILD_PREFIX.length),bytes:await readInside(traceRoot,child.path)});
   }
   ensure(same(bindAgentCubeWorkBuddyChildren(raw,replay,sources),children),'WORKBUDDY_ARCHIVE_CHILD_BINDING');
 }
 const transcript=(await readInside(traceRoot,index.transcript.path));ensure(sha(transcript)===index.transcript.sha256&&transcript.length===index.transcript.size,'WORKBUDDY_ARCHIVE_TRANSCRIPT_DRIFT');
 const events=transcript.toString('utf8').split(/\r?\n/).filter(x=>x.trim()).map(JSON.parse);ensure(same(events,replay.events)&&same(index.calls,replay.calls),'WORKBUDDY_ARCHIVE_TRANSCRIPT_REPLAY');
 const final=(await readInside(unitRoot,record.evidence.final_response_path)).toString('utf8');ensure(final===replay.final_response,'WORKBUDDY_ARCHIVE_FINAL_DRIFT');
 const cleanup=state.process_cleanup;ensure(cleanup?.schema==='wildclawbench.agentcube-process-cleanup/v1'&&cleanup.phase==='completed'&&cleanup.success===true&&cleanup.supported===true&&cleanup.platform==='win32'&&cleanup.after?.length===0&&cleanup.quiet_observed_milliseconds>=5000&&pathEqual(cleanup.workspace,bound.session.cwd),'WORKBUDDY_ARCHIVE_CLEANUP');
 return {status:'PASS',adapter:ADAPTER};
}
