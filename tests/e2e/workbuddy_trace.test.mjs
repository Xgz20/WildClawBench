import{test}from'node:test';import assert from'node:assert/strict';
import{analyzeWorkBuddy,bindAgentCubeWorkBuddyChildren}from'../../tools/report/e2e-shared/general-resource-supplements/agentcube-workbuddy-binding.mjs';

test('WorkBuddy explicit effort requires a matching verified readback independent of Max', () => {
  const f = fixture();
  f.options.requested_effort = 'adaptive-v2';
  const workflow = f.options.product_report.workflow;
  assert.throws(() => analyzeWorkBuddy(f.bytes(), f.options), /REASONING_UNVERIFIED/);
  Object.assign(workflow, {reasoning: 'adaptive-v2', actual_reasoning: 'adaptive-v2', reasoning_verified: true});
  assert.equal(analyzeWorkBuddy(f.bytes(), f.options).reasoning_effort, 'adaptive-v2');
  workflow.actual_reasoning = 'high';
  assert.throws(() => analyzeWorkBuddy(f.bytes(), f.options), /REASONING_UNVERIFIED/);
});

test('WorkBuddy team notices and wrapped background assignments use native provenance', () => {
  const f = fixture();
  const cwd = f.options.guest_cwd;
  const ctx = { cwd, sessionId: 'session-123456' };
  const notification = {
    ...ctx, id: 'notice', type: 'message', role: 'user',
    content: '<teammate-message teammate_id="system">Worker finished</teammate-message>',
    providerData: { agent: 'cli', conversationRequestId: 'r1', teammateMessage: { from: 'system' } },
  };
  f.rows.splice(3, 0, notification);
  const args = { subagent_type: 'sheet-agent', prompt: 'Check table' };
  Object.assign(f.rows[1], { name: 'Agent', arguments: JSON.stringify(args) });
  const spawn = { name: 'sheet-agent-1', taskId: 'agent-child', teamName: '_auto_session-123456', prompt: args.prompt };
  Object.assign(f.rows[2], { name: 'Agent', status: 'completed', providerData: { conversationRequestId: 'r1', toolResult: {
    renderer: { type: 'team-member-spawned', value: JSON.stringify(spawn) }, subAgent: { sessionId: 'agent-child' },
  } } });
  const bound = analyzeWorkBuddy(f.bytes(), f.options);
  assert.equal(bound.events.filter(e => e.type === 'user_message').length, 1);
  assert(bound.events.some(e => e.type === 'status' && e.content === 'workbuddy_system_teammate_message'));
  notification.providerData.startsNewUserRequest = true;
  assert.throws(() => analyzeWorkBuddy(f.bytes(), f.options), /SINGLE_TASK_BINDING_AMBIGUOUS/);
  delete notification.providerData.startsNewUserRequest;
  const child = { cwd, sessionId: 'child-session', type: 'message', role: 'user',
    content: '<teammate-message teammate_id="team-lead" summary="Initial task assignment for sheet-agent-1">\nCheck table\n</teammate-message>',
    providerData: { agent: 'sheet-agent-1', rootRequestId: 'r1', conversationRequestId: 'child-request' } };
  const source = { name: 'agent-child.jsonl', bytes: Buffer.from(JSON.stringify(child)) };
  assert.equal(bindAgentCubeWorkBuddyChildren(f.bytes(), bound, [source])[0].parent_call_id, 'call1');
  assert.throws(() => bindAgentCubeWorkBuddyChildren(f.bytes(), bound, [{ ...source, name: 'agent-other.jsonl' }]), /CHILD_PARENT_CALL_UNBOUND/);
});

test('bind an AgentCube child only to a matching completed primary Agent call', () => {
  const f = fixture();
  Object.assign(f.rows[1], { name: 'Agent', arguments: JSON.stringify({ subagent_type: 'sheet-agent', prompt: 'check table' }) });
  Object.assign(f.rows[2], { name: 'Agent', status: 'completed' });
  const primary = analyzeWorkBuddy(f.bytes(), f.options);
  const user = { type: 'message', role: 'user', content: 'check table', sessionId: 'child', cwd: f.options.guest_cwd,
    providerData: { rootRequestId: 'r1', conversationRequestId: 'child-req', agent: 'sheet-agent' } };
  const source = (...events) => ({ name: 'agent-child.jsonl', bytes: Buffer.from([user, ...events].map(x => JSON.stringify(x)).join('\n')) });
  assert.equal(bindAgentCubeWorkBuddyChildren(f.bytes(), primary, [source()])[0].parent_call_id, 'call1');
  const terminal = { type: 'acp-terminal-state', stopReason: 'cancelled', rootRequestId: 'r1', requestId: 'child-req',
    cwd: f.options.guest_cwd, providerData: { conversationRequestId: 'child-req' } };
  assert.equal(bindAgentCubeWorkBuddyChildren(f.bytes(), primary, [source(terminal)])[0].event_count, 2);
  assert.equal(bindAgentCubeWorkBuddyChildren(f.bytes(), primary, [source({...terminal, stopReason: 'end_turn'})])[0].parent_call_id, 'call1');
  for (const invalid of [{requestId: 'foreign'}, {rootRequestId: 'foreign'}, {sessionId: 'foreign'},
    {cwd: 'C:\\other'}, {stopReason: 'unknown'}, {providerData: {conversationRequestId: 'foreign'}}]) {
    assert.throws(() => bindAgentCubeWorkBuddyChildren(f.bytes(), primary, [source({...terminal, ...invalid})]), /CHILD_SCOPE_MISMATCH/);
  }
  assert.throws(() => bindAgentCubeWorkBuddyChildren(f.bytes(), primary, [source(terminal, terminal)]), /CHILD_SCOPE_MISMATCH/);
  user.providerData.rootRequestId = 'foreign';
  assert.throws(() => bindAgentCubeWorkBuddyChildren(f.bytes(), primary, [source()]), /CHILD_REQUEST_UNBOUND/);
  user.providerData.rootRequestId = 'r1';
  user.content = 'different';
  assert.throws(() => bindAgentCubeWorkBuddyChildren(f.bytes(), primary, [source()]), /CHILD_PARENT_CALL_UNBOUND/);
  user.content = 'check table';
  f.rows[2].status = 'failed';
  assert.throws(() => bindAgentCubeWorkBuddyChildren(f.bytes(), primary, [source()]), /CHILD_PARENT_CALL_UNBOUND/);
  assert.throws(() => bindAgentCubeWorkBuddyChildren(f.bytes(), primary, [source(terminal)]), /CHILD_PARENT_CALL_UNBOUND/);
});
function fixture(){const cwd='C:\\ProgramData\\WGUI\\workspace\\project',prompt='Do the task';const providerData={messageId:'m1',conversationRequestId:'r1',requestModelName:'GLM-5.3',usage:{requests:1,inputTokens:100,outputTokens:10,totalTokens:110},rawUsage:{prompt_tokens:100,completion_tokens:10,total_tokens:110,prompt_tokens_details:{cached_tokens:50}}};
 const rows=[{type:'message',role:'user',content:[{type:'input_text',text:'<user_query>'+prompt+'</user_query>'}],timestamp:'2026-11-17T00:00:00Z'},{type:'function_call',callId:'call1',name:'Read',arguments:'{}',providerData,timestamp:'2026-11-17T00:00:00.100Z'},{type:'function_call_result',callId:'call1',content:'data',timestamp:'2026-11-17T00:00:00.200Z'},{type:'message',role:'assistant',content:[{type:'output_text',text:'Done'}],status:'completed',providerData:{...providerData,messageId:'m2'},timestamp:'2026-11-17T00:00:01Z'}].map(x=>({sessionId:'session-123456',cwd,...x}));
 const options={identity:{batch_id:'b',unit_id:'u',task_id:'t',attempt_id:'a'},prompt,guest_cwd:cwd,requested_model:'GLM-5.3',raw_name:'s.jsonl',report:{schema_version:2,status:'completed'},product_report:{product_report:true,workflow:{workspace:cwd,model:'GLM-5.3'}},diagnostics:{model:'GLM-5.3',workspace:cwd,max_mode:false}};return {rows,options,bytes:()=>Buffer.from(rows.map(x=>JSON.stringify(x)).join('\n'))};}
test('bind native model, user, tools, final and deduplicated usage',()=>{const f=fixture(),b=analyzeWorkBuddy(f.bytes(),f.options);assert.deepEqual(b.missing,[]);assert.deepEqual(b.calls,[{call_id:'call1',call_sequence:1,result_sequence:2}]);assert.equal(b.native_resources.metrics.usage.total_tokens.value,220);assert.equal(b.final_response,'Done');});

function backgroundFixture() {
  const f = fixture();
  const [user, bash, result, answer] = f.rows;
  user.providerData = {agent:'cli', startsNewUserRequest:true, conversationRequestId:'r1'};
  bash.name = 'Bash';
  Object.assign(result, {name:'Bash', status:'completed', providerData:{conversationRequestId:'r1',
    toolResult:{terminalId:'term1', content:'Status: Running in background with task_id: job42'}},
    output:{text:'Status: Running in background with task_id: job42\nReason: foreground timeout'}});
  answer.id = 'answer';
  const pd = {agent:'cli', conversationRequestId:'bg'};
  const common = {sessionId:user.sessionId, cwd:user.cwd, timestamp:'2026-11-17T00:01:00Z', providerData:pd};
  f.rows.push(
    {type:'acp-terminal-state', parentId:'answer', cwd:user.cwd, requestId:'r1', rootRequestId:'r1', stopReason:'end_turn'},
    {type:'context-usage'},
    {...common, type:'message', role:'user', id:'notice', parentId:'answer',
      providerData:{...pd, isMeta:true, backgroundTaskNotification:true, __codebuddyInteractionType:'notification'},
      content:[{type:'input_text', text:'<task-notification>\n<task-id>job42</task-id>\n<tool-use-id>call1</tool-use-id>\n<status>completed</status>\n</task-notification>'}]},
    {...common, type:'function_call', id:'read', parentId:'notice', callId:'call2', name:'TaskOutput', arguments:'{"task_id":"job42"}'},
    {...common, type:'function_call_result', id:'read-result', parentId:'read', callId:'call2', name:'TaskOutput', status:'incomplete'},
    {...common, type:'message', role:'assistant', id:'followup', parentId:'read-result', status:'completed',
      providerData:{...answer.providerData, ...pd, messageId:'m3'}, content:'Background job finished'},
  );
  return f;
}

test('an authenticated background turn remains auditable without replacing the original final or time', () => {
  const f = backgroundFixture();
  const bound = analyzeWorkBuddy(f.bytes(), f.options);
  assert.equal(bound.session.turn_id, 'r1');
  assert.equal(bound.final_response, 'Done');
  assert.equal(bound.terminal_line, 4);
  assert.equal(bound.native_finished_at, new Date(f.rows[3].timestamp).toISOString());
  assert.equal(bound.native_resources.metrics.usage.total_tokens.value, 330);
  assert.deepEqual(bound.missing, []);
  assert.equal(bound.calls.length, 2);
  assert.deepEqual(bound.events.slice(-4).map(x => x.type), ['status','tool_call','tool_result','status']);
  assert.equal(bound.events.at(-1).native_status.content, 'Background job finished');
  assert.equal(bound.events.length + bound.filtered_native_event_count, f.rows.length);
});

test('a second request must be a closed read-only continuation of a known background job', () => {
  for (const mutate of [
    rows => { rows[4].stopReason = 'cancelled'; },
    rows => { rows[4].rootRequestId = 'other'; },
    rows => { rows.splice(4,1); },
    rows => { rows[6].providerData.isMeta = false; },
    rows => { rows[6].providerData.startsNewUserRequest = true; },
    rows => { delete rows[6].providerData.backgroundTaskNotification; },
    rows => { rows[6].content[0].text += '<user_query>new task</user_query>'; },
    rows => { rows[6].sessionId = 'foreign'; },
    rows => { rows[6].parentId = 'foreign'; },
    rows => { rows[2].output.text = 'Status: Running in background with task_id: job99'; },
    rows => { rows[2].name = 'Read'; },
    rows => { delete rows[2].providerData.toolResult; },
    rows => { rows[5].cwd = 'foreign'; },
    rows => { rows[7].arguments = '{"task_id":"foreign"}'; },
    rows => { rows[7].name = 'Bash'; },
    rows => { rows[8].callId = 'unknown'; },
    rows => { rows.length = 8; },
    rows => { rows[9].providerData.conversationRequestId = 'third'; },
  ]) {
    const f = backgroundFixture();
    mutate(f.rows);
    assert.throws(() => analyzeWorkBuddy(f.bytes(), f.options), /WORKBUDDY_/, String(mutate));
  }
});
test('reject cross-workspace, wrong prompt/model, unverified Max and incomplete native terminal',()=>{for(const kind of ['cwd','prompt','model','max','terminal']){const f=fixture();if(kind==='cwd')f.rows[1].cwd='C:\\other';if(kind==='prompt')f.options.prompt='different';if(kind==='model')f.rows[1].providerData.requestModelName='different';if(kind==='max')f.options.requested_max_mode=true;if(kind==='terminal')delete f.rows.at(-1).status;assert.throws(()=>analyzeWorkBuddy(f.bytes(),f.options),/WORKBUDDY_/);}});
test('missing raw provider counters remain unknown instead of normalized zero',()=>{const f=fixture();for(const row of f.rows)if(row.providerData){delete row.providerData.rawUsage;row.providerData.usage={requests:1,inputTokens:0,outputTokens:0,totalTokens:0}};assert.equal(analyzeWorkBuddy(f.bytes(),f.options).native_resources.metrics.usage.total_tokens.value,null);});

test('replay accepts only the observed WorkBuddy inline context newline projection', () => {
  const f = fixture();
  const prompt = '工作区公开指令（AGENTS.md）：\n\n# 范围\n只用公开资料。\n\n任务：\n\n调研指定主题';
  const prolog = '<system-reminder data-role="user-context">VM</system-reminder>\n';
  const record = (text, prefix = prolog) => [{type: 'input_text', text: prefix + '<user_query>' + text + '</user_query>'}];
  f.options = {...f.options, prompt};
  f.options.product_report.product_version = '5.9.3';
  const collapsed = prompt.replace(/\n{2,}/g, '\n');
  f.rows[0].content = record(collapsed);
  const bound = analyzeWorkBuddy(f.bytes(), f.options);
  assert.equal(bound.prompt_transport.kind, 'workbuddy-user-query-inline-context-blank-lines-collapsed');
  assert.equal(bound.prompt_transport.dropped_linefeeds, 3);
  assert.notEqual(bound.prompt_sha256, bound.prompt_transport.decoded_text_sha256);
  for (const [observed, prefix] of [[collapsed + '。', prolog], [collapsed, ''], [prompt.replaceAll('\n', ''), prolog]]) {
    f.rows[0].content = record(observed, prefix);
    assert.throws(() => analyzeWorkBuddy(f.bytes(), f.options), /WORKBUDDY_PROMPT_MISMATCH/);
  }
  f.options.prompt = prompt + '\n第二行';
  f.rows[0].content = record(collapsed + '\n第二行');
  assert.throws(() => analyzeWorkBuddy(f.bytes(), f.options), /WORKBUDDY_PROMPT_MISMATCH/);
});

test('a split WorkBuddy envelope can collapse blank lines only inside the sole verified user query', () => {
  const example = () => {
    const f = fixture();
    f.options.prompt = 'First line\n\nSecond line\nLast line';
    f.options.product_report.product_version = '5.13.1.0';
    const block = text => ({type: 'input_text', text});
    f.rows[0].providerData = {agent:'cli', startsNewUserRequest:true, conversationRequestId:'r1'};
    f.rows[0].content = [
      block('<system-reminder data-role="user-context">VM</system-reminder>'),
      block('<system-reminder data-role="additional-data">Time</system-reminder>'),
      block('<user_query>First line\nSecond line\nLast line</user_query>'),
    ];
    return f;
  };
  const f = example();
  const bound = analyzeWorkBuddy(f.bytes(), f.options);
  assert.equal(bound.prompt_transport.dropped_linefeeds, 1);
  assert.equal(bound.prompt_transport.kind, 'workbuddy-user-query-blank-lines-collapsed');
  assert.deepEqual(bound.missing, []);
  for (const mutate of [
    row => { row.content[2].text = row.content[2].text.replace('Second', 'Other'); },
    row => { row.content[2].text = row.content[2].text.replace('line\nSecond', 'lineSecond'); },
    row => { row.content[1].text += 'another instruction'; },
    row => { row.content[1].text = '<user_query>second request</user_query>'; },
    row => { row.content[1].type = 'image'; },
    row => { row.providerData.startsNewUserRequest = false; },
    row => { row.providerData.isMeta = true; },
  ]) {
    const invalid = example();
    mutate(invalid.rows[0]);
    assert.throws(() => analyzeWorkBuddy(invalid.bytes(), invalid.options), /WORKBUDDY_/);
  }
});

test('WorkBuddy 5.12.2 binds multiline tasks and reads custom-provider counters', () => {
  const f = fixture();
  f.options.prompt = 'First line\n\nSecond line\nThird line';
  f.options.product_report.product_version = '5.12.2';
  const prolog = '<system-reminder data-role="user-context">VM</system-reminder>\n';
  f.rows[0].content = [{type: 'input_text', text: prolog + '<user_query>First line\nSecond line\nThird line</user_query>'}];
  for (const row of [f.rows[1], f.rows[3]]) {
    row.providerData.rawUsage = {inputTokens: 100, outputTokens: 10, totalTokens: 110};
  }
  const bound = analyzeWorkBuddy(f.bytes(), f.options);
  assert.equal(bound.prompt_transport.dropped_linefeeds, 1);
  assert.equal(bound.native_resources.metrics.usage.total_tokens.value, 220);
  for (const row of [f.rows[1], f.rows[3]]) {
    row.providerData.rawUsage = {inputTokens: 0, outputTokens: 0, totalTokens: 0};
    row.providerData.usage = {requests: 1, inputTokens: 0, outputTokens: 0, totalTokens: 0};
  }
  assert.equal(analyzeWorkBuddy(f.bytes(), f.options).native_resources.metrics.usage.total_tokens.value, null);
  f.rows[0].content[0].text = f.rows[0].content[0].text.replace('Second line', 'Different');
  assert.throws(() => analyzeWorkBuddy(f.bytes(), f.options), /WORKBUDDY_PROMPT_MISMATCH/);
});

test('background Agent requires scoped TaskOutput and a later parent answer', () => {
  const f = fixture();
  const ctx = {sessionId:'session-123456', cwd:f.options.guest_cwd, providerData:{conversationRequestId:'r1'}};
  const args = {run_in_background:true,subagent_type:'sheet-agent',prompt:'do work'};
  const descriptor = {version:1, mode:'background', parentToolCallId:'call1',
    sessionId:'agent-one',parentSessionId:ctx.sessionId,rootSessionId:ctx.sessionId,
    rootRequestId:'r1',agentNickname:'sheet-agent-1',role:'sheet-agent'};
  Object.assign(f.rows[1], {name:'Agent',arguments:JSON.stringify(args)});
  Object.assign(f.rows[2], {name:'Agent',status:'completed',providerData:{...ctx.providerData,toolResult:{
    subAgent:{sessionId:'agent-one',descriptor},renderer:{type:'text',value:'<persisted-output>\nexternal\n</persisted-output>'}
  }}});
  const check = () => analyzeWorkBuddy(f.bytes(), f.options);
  assert.throws(check,/BACKGROUND_PENDING/);
  const query = {...ctx,type:'function_call',name:'TaskOutput',callId:'poll',arguments:'{"task_id":"agent-one"}'};
  const result = {...ctx,type:'function_call_result',name:'TaskOutput',callId:'poll',status:'completed',
    output:{text:'Task ID: agent-one\nStatus: running'}};
  const last = f.rows.pop();
  f.rows.push(query,result,last);
  assert.throws(check,/BACKGROUND_PENDING/);
  result.output.text = 'Task ID: agent-other\nStatus: completed';
  assert.throws(check,/BACKGROUND_PENDING/);
  result.output.text = 'Task ID: agent-one\nStatus: completed';
  const binding = check();
  result.name = 'Read';
  assert.throws(check,/BACKGROUND_UNBOUND/);
  result.name = 'TaskOutput';
  delete f.rows[2].providerData.conversationRequestId;
  assert.throws(check,/BACKGROUND_UNBOUND/);
  f.rows[2].providerData.conversationRequestId = 'r1';
  const first = {...ctx,sessionId:'inner',type:'message',role:'user',
    content:'<teammate-message teammate_id="team-lead" summary="Initial task assignment for sheet-agent-1">\ndo work\n</teammate-message>',
    providerData:{rootRequestId:'r1',conversationRequestId:'other',agent:'sheet-agent-1'}};
  const child = {name:'agent-one.jsonl',bytes:Buffer.from(JSON.stringify(first))};
  assert.equal(bindAgentCubeWorkBuddyChildren(f.bytes(), binding, [child])[0].parent_call_id,'call1');
  descriptor.rootRequestId = 'foreign';
  assert.throws(check,/BACKGROUND_UNBOUND/);
  assert.throws(() => bindAgentCubeWorkBuddyChildren(f.bytes(), binding, [child]),/PARENT_CALL_UNBOUND/);
});
