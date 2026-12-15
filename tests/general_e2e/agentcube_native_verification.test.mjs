import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdtemp, mkdir, writeFile, rm } from 'node:fs/promises';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { verifyAgentCubeNative } from '../../tools/report/skills/general-e2e/collect-general-e2e/scripts/lib/agentcube-native-verification.mjs';

const sha = value => createHash('sha256').update(value).digest('hex');

async function fixture(t) {
  const unitRoot = await mkdtemp(join(tmpdir(), 'wcb-agentcube-proof-'));
  t.after(() => rm(unitRoot, { recursive: true, force: true }));
  const traceRoot = join(unitRoot, 'trace');
  await mkdir(join(traceRoot, 'raw'), { recursive: true });
  await mkdir(join(traceRoot, 'bindings'), { recursive: true });
  const cwd = 'C:\\ProgramData\\WGUI\\workspace\\project';
  const identity = { batch_id: 'b', unit_id: 'u', task_id: 't', attempt_id: 'a' };
  const prompt = 'fixture task';
  const rows = [
    { type: 'session_meta', payload: { id: 'native', cwd } },
    { type: 'turn_context', payload: { turn_id: 'turn', cwd, model: 'spark-x2.6', effort: 'high' } },
    { type: 'event_msg', payload: { type: 'user_message', message: prompt } },
    { type: 'response_item', payload: { type: 'function_call', call_id: 'call', name: 'write', arguments: '{"file":"answer"}' } },
    { type: 'response_item', payload: { type: 'function_call_output', call_id: 'call', output: 'ok' } },
    { type: 'event_msg', payload: { type: 'task_complete', turn_id: 'turn', last_agent_message: 'done' } },
  ];
  const transcript = [
    { type: 'tool_call', tool: { call_id: 'call', name: 'write', arguments: { file: 'answer' } } },
    { type: 'tool_result', tool: { call_id: 'call', result: 'ok' } },
  ];
  const raw = Buffer.from(rows.map(row => JSON.stringify(row)).join('\n') + '\n');
  const state = { schema: 'wildclawbench.agentcube-execution-proof/v1', identity,
    unit: { backend: 'agentcube', harness: 'astronstudio', model: 'spark-x2.6', reasoning_effort: 'high' },
    report: { schema_version: 2, status: 'completed' }, prompt_sha256: sha(prompt),
    native_binding: { session: { cwd }, raw_sha256: sha(raw) },
    process_cleanup: { schema: 'wildclawbench.agentcube-process-cleanup/v1', phase: 'completed',
      supported: true, success: true, before: [], after: [], root_pid: null, disposition: 'already_exited',
      workspace: cwd, quiet_observed_milliseconds: 5000 } };
  const record = { identity, session: { cwd, verified: true, thread_id: null, session_id: 'native', turn_id: 'turn' },
    model: { requested_id: 'spark-x2.6', actual_id: 'spark-x2.6', reasoning_effort: 'high' },
    prompt: { sha256: sha(prompt) }, evidence: { final_response_path: 'final.md' } };
  const index = { identity, adapter: { id: 'agentcube-astudio-native' },
    raw_trace: [{ path: 'raw/rollout.jsonl', sha256: sha(raw), size: raw.length }],
    transcript: { path: 'transcript.jsonl' }, calls: [{ call_id: 'call' }] };
  await writeFile(join(traceRoot, 'raw/rollout.jsonl'), raw);
  await writeFile(join(unitRoot, 'final.md'), 'done');
  async function verify() {
    const stateBytes = Buffer.from(JSON.stringify(state));
    await writeFile(join(traceRoot, 'bindings/execution-proof.json'), stateBytes);
    await writeFile(join(traceRoot, 'transcript.jsonl'), transcript.map(row => JSON.stringify(row)).join('\n'));
    return verifyAgentCubeNative({ unitRoot, traceRoot, stateBytes, index, record });
  }
  async function rewriteRaw() {
    const bytes = Buffer.from(rows.map(row => JSON.stringify(row)).join('\n') + '\n');
    state.native_binding.raw_sha256 = sha(bytes);
    Object.assign(index.raw_trace[0], { sha256: sha(bytes), size: bytes.length });
    await writeFile(join(traceRoot, 'raw/rollout.jsonl'), bytes);
  }
  return { state, record, transcript, rows, index, rewriteRaw, verify, unitRoot, traceRoot };
}

async function searchFixture(t, parserFailure = false) {
  const value = await fixture(t);
  const tools = [{ type: 'function', name: 'inspect', parameters: { type: 'object' } }];
  const args = { query: 'inspect', limit: 20 }, metadata = { turn_id: 'turn' };
  const call = { type: 'response_item', payload: { type: 'tool_search_call', call_id: 'search',
    execution: 'client', arguments: args, internal_chat_message_metadata_passthrough: metadata } };
  const result = { type: 'response_item', payload: parserFailure
    ? { type: 'function_call_output', call_id: '', output: 'failed to parse tool_search arguments: invalid limit',
        internal_chat_message_metadata_passthrough: metadata }
    : { type: 'tool_search_output', call_id: 'search', execution: 'client', status: 'completed', tools } };
  value.rows.splice(5, 0, call, result);
  value.transcript.push({ type: 'tool_call', tool: { call_id: 'search', name: 'tool_search', arguments: args } },
    { type: 'tool_result', tool: { call_id: 'search', result: parserFailure ? result.payload.output : { tools } } });
  value.index.calls.push({ call_id: 'search' });
  await value.rewriteRaw();
  return { ...value, call, result };
}

test('AStudio prepared model alias is bound to the exact custom model ID', async t => {
  const value = await fixture(t);
  const provider = Buffer.from('11111111-2222-3333-4444-555555555555').toString('base64');
  const model = 'org/My-model';
  const alias = 'custom/' + provider + '/1/' + Buffer.from(model).toString('base64');
  value.rows[1].payload.model = alias;
  value.state.unit = {...value.state.unit, model, reasoning_effort: null, custom_model: {api_format: 'openai_response'}};
  value.state.native_binding.native_model = alias;
  value.record.model = {requested_id: model, actual_id: model};
  await value.rewriteRaw();
  await value.verify();
  value.record.model.actual_id = model.toLowerCase();
  await assert.rejects(value.verify(), /MODEL_BINDING_MISMATCH/);
  value.record.model.actual_id = model;
  value.state.native_binding.native_model = model;
  await assert.rejects(value.verify(), /MODEL_BINDING_MISMATCH/);
});

test('client tool search is counted and its catalog is independently verified', async t => {
  const value = await searchFixture(t);
  assert.equal((await value.verify()).native_tool_calls, 2);
  value.transcript[3].tool.result = { tools: [] };
  await assert.rejects(value.verify(), /TOOL_RESULT_MISMATCH/);
});

test('AStudio custom configuration revision and explicit effort are replayed', async t => {
  const value = await fixture(t);
  const provider = Buffer.from('11111111-2222-3333-4444-555555555555').toString('base64');
  const model = 'org/My-model';
  const alias = 'custom/' + provider + '/2/' + Buffer.from(model).toString('base64');
  value.rows[1].payload.model = alias;
  value.rows[1].payload.effort = 'low';
  value.state.unit = {...value.state.unit, model, reasoning_effort: 'low', custom_model: {api_format: 'openai_response'}};
  value.state.native_binding.native_model = alias;
  value.record.model = {requested_id: model, actual_id: model, reasoning_effort: 'low'};
  await value.rewriteRaw();
  await value.verify();
  value.state.unit.reasoning_effort = 'high';
  await assert.rejects(value.verify(), /REASONING_BINDING_MISMATCH/);
});

test('missing tool search transcript events still fail coverage', async t => {
  const value = await searchFixture(t);
  value.transcript.splice(2);
  await assert.rejects(value.verify(), /TOOL_COVERAGE_MISMATCH/);
});

test('client tool search arguments cannot be rewritten', async t => {
  const value = await searchFixture(t);
  value.transcript[2].tool.arguments = { query: 'different' };
  await assert.rejects(value.verify(), /TOOL_CALL_MISMATCH/);
});

test('tool search rejects server execution, malformed catalogs and mismatched IDs', async t => {
  for (const [alter, expected] of [
    [value => { value.call.payload.execution = 'server'; }, /TOOL_SEARCH_CALL_INVALID/],
    [value => { value.result.payload.tools[0].parameters = 'not an object'; }, /TOOL_SEARCH_OUTPUT_INVALID/],
    [value => { value.result.payload.tools.push(value.result.payload.tools[0]); }, /TOOL_SEARCH_OUTPUT_INVALID/],
    [value => { value.result.payload.call_id = 'call'; }, /TOOL_RESULT_ID_INVALID/],
  ]) {
    const value = await searchFixture(t);
    alter(value);await value.rewriteRaw();
    await assert.rejects(value.verify(), expected);
  }
});

test('adjacent parser failure replays the original empty ID without changing native bytes', async t => {
  const value = await searchFixture(t, true);
  const before = value.state.native_binding.raw_sha256;
  assert.equal((await value.verify()).native_tool_calls, 2);
  assert.equal(value.result.payload.call_id, '');
  assert.equal(value.state.native_binding.raw_sha256, before);
});

test('empty-ID parser failures cannot bind across events or native turns', async t => {
  for (const mode of ['intervening-event', 'other-turn']) {
    const value = await searchFixture(t, true);
    if (mode === 'intervening-event') value.rows.splice(6, 0, { type: 'event_msg', payload: { type: 'warning' } });
    else value.result.payload.internal_chat_message_metadata_passthrough = { turn_id: 'other' };
    await value.rewriteRaw();
    await assert.rejects(value.verify(), /TOOL_RESULT_ID_INVALID/);
  }
});

test('controller-closed AStudio requires an observed quiet period', async t => {
  const value = await fixture(t);
  assert.equal((await value.verify()).native_tool_calls, 1);
  value.state.process_cleanup.quiet_observed_milliseconds = 4999;
  await assert.rejects(value.verify(), /CLEANUP_UNVERIFIED/);
});

async function recoveredFixture(t) {
  const value = await fixture(t);
  const { unitRoot, traceRoot } = value;
  const { readFile } = await import('node:fs/promises');
  await mkdir(join(traceRoot, 'bindings/recovery'));
  const archive = Buffer.from('fixture-original-archive');
  const schema = 'wildclawbench.agentcube-native-terminal-recovery/v1';
  value.state.session_id = 'sandbox';
  value.state.report = {schema, status:'completed', controller_run_report_available:false,
    terminal_source:'original-native-task_complete', sut_prompt_repeated:false,
    capsule_sha256:sha(archive), session_id:'sandbox', attempt_id:'a'};
  value.state.native_terminal_recovery = {schema, capsule_sha256:sha(archive),
    capsule:'bindings/recovery/original.zip', source_manifest:'bindings/recovery/manifest.json',
    post_cleanup:'bindings/recovery/post.json', post_task_collection_only:true, semantic_intervention_count:0};
  const manifest = {schema:'astudio.original-session-readonly-recovery/v1', session_id:'sandbox',
    original_execution_attempt:'a', sut_prompt_repeated:false, application_restarted:false,
    quiet_observed_milliseconds:5000, files:[{path:'native/rollout.jsonl',
      sha256:value.state.native_binding.raw_sha256, size:(await readFile(join(traceRoot,'raw/rollout.jsonl'))).length}]};
  const post = {schema:'astudio.original-session-post-task-cleanup/v1', session_id:'sandbox',
    original_execution_attempt:'a', original_archive_sha256:sha(archive), sut_prompt_repeated:false,
    cleanup:value.state.process_cleanup, files:structuredClone(manifest.files)};
  await writeFile(join(traceRoot,'bindings/recovery/original.zip'), archive);
  async function verify() {
    await writeFile(join(traceRoot,'bindings/recovery/manifest.json'), JSON.stringify(manifest));
    await writeFile(join(traceRoot,'bindings/recovery/post.json'), JSON.stringify(post));
    return value.verify();
  }
  return {value, manifest, post, verify};
}

test('native recovery uses a separate source and replays post-cleanup bytes', async t => {
  const f = await recoveredFixture(t);
  assert.equal((await f.verify()).verified, true);
  f.post.files[0].sha256 = 'changed';
  await assert.rejects(f.verify(), /RECOVERY_POST_FILE_DRIFT/);
});

test('recovered native terminal cannot be relabelled as a controller report', async t => {
  const f = await recoveredFixture(t);
  f.value.state.report.controller_run_report_available = true;
  await assert.rejects(f.verify(), /RECOVERY_SOURCE_INVALID/);
});

test('explicit process cleanup binds its root identity', async t => {
  const value = await fixture(t);
  Object.assign(value.state.process_cleanup, { root_pid: 123, disposition: 'stopped_owned_tree',
    before: [{ pid: 123, name: 'AStudio.exe', path: 'C:\\Programs\\AStudio\\AStudio.exe', created: 'observed' }] });
  assert.equal((await value.verify()).verified, true);
  value.state.process_cleanup.before[0].name = 'unrelated.exe';
  await assert.rejects(value.verify(), /PROCESS_ROOT_INVALID/);
});

test('missing normalized native tool events cannot pass collection', async t => {
  const value = await fixture(t);
  value.transcript.pop();
  await assert.rejects(value.verify(), /TOOL_COVERAGE_MISMATCH/);
});

test('requested and observed model must match independently', async t => {
  const value = await fixture(t);
  value.state.unit.model = 'different-model';
  await assert.rejects(value.verify(), /MODEL_BINDING_MISMATCH/);
});

test('unproven empty process observations cannot pass as cleanup', async t => {
  const value = await fixture(t);
  delete value.state.process_cleanup.disposition;
  await assert.rejects(value.verify(), /PROCESS_ROOT_INVALID/);
});

test('an exited AStudio root can leave verified workspace descendants for cleanup', async t => {
  const value = await fixture(t);
  const cwd = value.record.session.cwd;
  const curl = {pid: 21, parent_pid: 12, name: 'curl.exe', path: 'C:\\Windows\\System32\\curl.exe',
    created: '2026-12-02T12:33:23.9887350Z', command: `curl.exe -o "${cwd}\\results\\report.pdf"`};
  const console = {pid: 22, parent_pid: 21, name: 'conhost.exe', path: 'C:\\Windows\\System32\\conhost.exe',
    created: '2026-12-02T12:33:24.0298900Z', command: 'conhost.exe'};
  const cleanup = value.state.process_cleanup;
  Object.assign(cleanup, {platform: 'win32', late_process_detected: false, before: [console, curl]});
  assert.equal((await value.verify()).verified, true);
  console.parent_pid = 13;
  await assert.rejects(value.verify(), /PROCESS_ROOT_INVALID/);
  console.parent_pid = 21;
  curl.command = `curl.exe -o "${cwd}-other\\results\\report.pdf"`;
  await assert.rejects(value.verify(), /PROCESS_ROOT_INVALID/);
});

test('AStudio builtin web fetch short name still binds the same call and arguments', async t => {
  const value = await fixture(t);
  value.rows[3].payload.namespace = 'mcp__acode';
  value.rows[3].payload.name = 'astron_web_fetch';
  value.transcript[0].tool.name = 'astron_web_fetch';
  await value.rewriteRaw();
  assert.equal((await value.verify()).native_tool_calls, 1);
  value.transcript[0].tool.arguments.file = 'different';
  await assert.rejects(value.verify(), /TOOL_CALL_MISMATCH/);
});

test('MCP end metadata must bind to the canonical call and result', async t => {
  const value = await fixture(t);
  value.rows[3].payload.name = 'mcp__acode_apps__connector_sites__manage_site';
  value.rows[3].payload.arguments = '{"operation":"create"}';
  Object.assign(value.transcript[0].tool, { name: value.rows[3].payload.name, arguments: { operation: 'create' } });
  const end = { type: 'event_msg', payload: { type: 'mcp_tool_call_end', call_id: 'call',
    invocation: { server: 'acode_apps', tool: 'manage_site', arguments: { operation: 'create' } }, result: { Ok: {} } } };
  value.rows.push(end);
  await value.rewriteRaw();
  assert.equal((await value.verify()).native_tool_calls, 1);
  end.payload.invocation.arguments.operation = 'delete';
  await value.rewriteRaw();
  await assert.rejects(value.verify(), /MCP_INVOCATION_MISMATCH/);
});

test('single pasted prompt is independently decoded and its native bytes stay bound', async t => {
  const value = await fixture(t);
  const message = `<pasted_text>\n${JSON.stringify([{ text: 'fixture task' }])}\n</pasted_text>`;
  value.rows[2].payload.message = message;
  value.state.native_binding.prompt_transport = { kind: 'astudio-single-pasted-text-json',
    native_message_sha256: sha(message), decoded_text_sha256: sha('fixture task') };
  await value.rewriteRaw();
  assert.equal((await value.verify()).verified, true);
  value.state.native_binding.prompt_transport.native_message_sha256 = sha('different');
  await assert.rejects(value.verify(), /PROMPT_MISMATCH/);
});

test('pasted prompt rejects extra content, entries, fields and changed text', async t => {
  const value = await fixture(t);
  for (const [entries, prefix, suffix] of [
    [[{ text: 'different' }], '', ''],
    [[{ text: 'fixture task' }, { text: 'extra' }], '', ''],
    [[{ text: 'fixture task', file: 'extra' }], '', ''],
    [[{ text: 'fixture task' }], 'extra\n', ''],
    [[{ text: 'fixture task' }], '', '\nextra'],
  ]) {
    const message = `${prefix}<pasted_text>\n${JSON.stringify(entries)}\n</pasted_text>${suffix}`;
    value.rows[2].payload.message = message;
    value.state.native_binding.prompt_transport = { kind: 'astudio-single-pasted-text-json',
      native_message_sha256: sha(message), decoded_text_sha256: sha(entries[0].text) };
    await value.rewriteRaw();
    await assert.rejects(value.verify(), /PROMPT_MISMATCH/);
  }
});

test('replay recomputes the native representation from the frozen effective prompt', async t => {
  const v = await fixture(t);
  const expected = '@sites-skills\n参考：github.com/example/project，保留 chmod /tmp';
  const folder = join(v.unitRoot, 'execution/tasks/t');
  await mkdir(folder, { recursive: true });
  await writeFile(join(folder, 'PROMPT.md'), expected);
  v.state.prompt_sha256 = v.record.prompt.sha256 = sha(expected);
  const transport = v.state.native_binding.prompt_transport = {
    profile: 'astudio-effective-prompt/v1', status: 'equivalent', kind: 'astudio-single-pasted-text-json',
    effective_prompt_sha256: sha(expected), transforms: ['pasted_text', 'line_endings', 'github_https'],
  };
  async function replace(text, duplicate = false) {
    const body = '[{' + (duplicate ? '"text":"extra",' : '') + '"text":' + JSON.stringify(text) + '}]';
    const message = '<pasted_text>' + body + '</pasted_text>';
    v.rows[2].payload.message = message;
    transport.native_message_sha256 = sha(message);
    transport.decoded_text_sha256 = sha(text);
    await v.rewriteRaw();
  }
  const linked = expected.replace('\n', '\r\n').replace('github.com', 'https://github.com');
  await replace(linked);
  await v.verify();
  for (const changed of [linked.replace('/tmp', 'Tmp'), linked.slice(1), linked + '\ufffc']) {
    await replace(changed);
    await assert.rejects(v.verify(), /NATIVE_PROMPT_MISMATCH/);
  }
  await replace(linked, true);
  await assert.rejects(v.verify(), /NATIVE_PROMPT_MISMATCH/);
  await replace(linked);
  transport.transforms.pop();
  await assert.rejects(v.verify(), /NATIVE_PROMPT_MISMATCH/);
  transport.transforms.push('github_https');
  await writeFile(join(folder, 'PROMPT.md'), expected + ' drift');
  await assert.rejects(v.verify(), /NATIVE_PROMPT_MISMATCH/);
});

test('an exact prompt cannot override a foreign turn or a tampered verification receipt', async t => {
  const v = await fixture(t);
  const hash = v.state.prompt_sha256;
  const transport = v.state.native_binding.prompt_transport = {
    profile: 'astudio-effective-prompt/v1', kind: 'plain-text', status: 'exact', transforms: [],
    effective_prompt_sha256: hash, native_message_sha256: hash, decoded_text_sha256: hash,
  };
  await v.verify();
  transport.native_message_sha256 = sha('other');
  await assert.rejects(v.verify(), /NATIVE_PROMPT_MISMATCH/);
  transport.native_message_sha256 = hash;
  v.rows[2].payload.turn_id = 'other';
  await v.rewriteRaw();
  await assert.rejects(v.verify(), /NATIVE_BINDING_INVALID/);
});
