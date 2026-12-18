import { createHash } from 'node:crypto';
import { readFile, lstat } from 'node:fs/promises';
import { resolve, relative, isAbsolute, win32 } from 'node:path';

const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const ensure = (condition, code) => { if (!condition) throw Error(`PRODUCT_${code}`); };
const canonical = text => String(text ?? '').replace(/\r\n/g, '\n').trim();
const textOf = value => typeof value === 'string' ? value : Array.isArray(value)
  ? value.filter(x => typeof x?.text === 'string').map(x => x.text).join('\n') : '';
const pathEqual = (a, b) => typeof a === 'string' && typeof b === 'string'
  && win32.normalize(a).toLowerCase() === win32.normalize(b).toLowerCase();
const stamp = value => {
  const date = new Date(typeof value === 'number' && value < 1e11 ? value * 1000 : value);
  return value != null && Number.isFinite(date.getTime()) ? date.toISOString() : null;
};
const ordered = value => Array.isArray(value) ? value.map(ordered)
  : value && typeof value === 'object'
    ? Object.fromEntries(Object.keys(value).sort().map(key => [key, ordered(value[key])]))
    : value;
const same = (a, b) => JSON.stringify(ordered(a)) === JSON.stringify(ordered(b));
const deliveryHint = '\n\n请在对话中直接用文字完整作答，不要生成文档文件。';

// The client may prepend a Skill invocation instruction to the frozen user input.
// Accept the exact wrapper only, then verify its actual launch on the active turn.
function qwenPrompt(row, prompt) {
  const r = row.value;
  if (r.type !== 'user' || r.isMeta) return null;
  const actual = canonical(r.humanInput?.text);
  if (actual === canonical(prompt)) return {row};
  const skill = /^This request must be fulfilled using the "([A-Za-z0-9_-]+)" skill\./.exec(actual)?.[1];
  if (!skill || r.origin?.kind !== 'human' || r.humanInput.mode !== 'prompt') return null;
  const prefix = `This request must be fulfilled using the "${skill}" skill. `
    + 'Invoke the Skill tool with that exact name first, then follow the returned instructions. '
    + "The returned content is the skill's SKILL.md; do not reread it merely to load the skill. "
    + 'Resolve any required referenced files relative to the exact base directory returned by the tool; '
    + 'never guess, shorten, or reconstruct its cache path. If loading fails, report the tool error '
    + 'rather than searching unrelated directories. Do NOT claim this capability is unavailable without trying to load it.\n\n';
  const blocks = r.message?.content;
  if (actual !== prefix + canonical(prompt) || !Array.isArray(blocks)
      || !blocks.some(b => b.type === 'text' && canonical(b.text) === actual)) return null;
  return {row, skill};
}

function qwenSkillContexts(scoped, owners) {
  // Parallel launches have sibling tool results followed by a chain of meta
  // messages. Each launch can authorize one context, within that group only.
  const contexts = new Map(), pending = new Map();
  let previousMeta;
  for (const {value: r, line} of scoped) {
    const content = r.message?.content;
    if (r.type === 'assistant') {
      pending.clear();
      previousMeta = undefined;
      continue;
    }
    if (r.type !== 'user' || r.humanInput != null) continue;
    if (Array.isArray(content) && content.length && content.every(b => b.type === 'tool_result')) {
      if (previousMeta) pending.clear();
      previousMeta = undefined;
      for (const result of content) {
        const owner = owners.get(result.tool_use_id);
        if (!owner || owner.uuid !== r.parentUuid || owner.line >= line) continue;
        const call = owner.call;
        const skill = call?.input?.skill;
        if (call?.name === 'Skill' && typeof skill === 'string' && /^[A-Za-z0-9_-]+$/.test(skill)
            && !result.is_error && canonical(textOf(result.content)) === 'Launching skill: ' + skill) {
          pending.set(skill, {result: r.uuid, call: call.id});
        }
      }
      continue;
    }
    if (r.isMeta !== true || typeof content !== 'string') continue;
    const path = /^Base directory for this skill: ([^\r\n]+)\r?\n/.exec(content)?.[1];
    const skill = path && win32.basename(path.trim());
    const launch = pending.get(skill);
    if (!launch || !r.parentUuid) continue;
    const linked = previousMeta ? r.parentUuid === previousMeta
      : [...pending.values()].some(item => item.result === r.parentUuid);
    if (!linked) continue;
    contexts.set(line, launch.call);
    pending.delete(skill);
    previousMeta = r.uuid;
  }
  return contexts;
}

function qwenTurn(rows, prompt, sid) {
  ensure(rows.every(({ value }) => !value.sessionId || value.sessionId === sid), 'SESSION_MISMATCH');
  const nodes = new Map(rows.filter(r => typeof r.value.uuid === 'string').map(r => [r.value.uuid, r]));
  let leaf = rows.findLast(r => r.value.type === 'active-leaf')?.value.leafUuid;
  ensure(leaf, 'ACTIVE_LEAF_MISSING');
  const branch = [], seen = new Set();
  while (leaf != null) {
    ensure(!seen.has(leaf) && nodes.has(leaf), 'ACTIVE_BRANCH_INVALID');
    seen.add(leaf);
    const row = nodes.get(leaf);
    if (['user', 'assistant'].includes(row.value.type) && !row.value.isSidechain) branch.push(row);
    leaf = row.value.parentUuid;
  }
  branch.reverse();
  const users = branch.map(r => qwenPrompt(r, prompt)).filter(Boolean);
  ensure(users.length === 1, 'PROMPT_AMBIGUOUS');
  const start = branch.indexOf(users[0].row);
  const turn = branch.slice(start);
  // Parallel tool results may be siblings of the active parent chain.
  // Reattach only direct result children of calls owned by this exact turn.
  const owners = new Map();
  for (const row of turn) if (row.value.type === 'assistant'
      && Array.isArray(row.value.message?.content)) {
    for (const block of row.value.message.content) if (block.type === 'tool_use') {
      ensure(!owners.has(block.id), 'TOOL_CALL_INVALID');
      owners.set(block.id, {uuid: row.value.uuid, line: row.line, call: block});
    }
  }
  const included = new Set(turn.map(row => row.line));
  const results = rows.filter(row => !included.has(row.line) && row.value.type === 'user'
    && !row.value.isSidechain && Array.isArray(row.value.message?.content)
    && row.value.message.content.length && row.value.message.content.every(block =>
      block.type === 'tool_result' && owners.has(block.tool_use_id)
      && owners.get(block.tool_use_id).uuid === row.value.parentUuid));
  const scoped = [...turn, ...results].sort((a, b) => a.line - b.line);
  const skillContexts = qwenSkillContexts(scoped, owners);
  ensure(!scoped.slice(1).some(r => r.value.type === 'user' && !skillContexts.has(r.line) && !(
    r.value.humanInput == null && Array.isArray(r.value.message?.content) && r.value.message.content.length
    && r.value.message.content.every(b => b.type === 'tool_result'))), 'ADDITIONAL_USER_TURN');
  const skill = users[0].skill;
  if (skill) {
    const first = owners.values().next().value?.call;
    ensure(first?.name === 'Skill' && first.input?.skill === skill && [...skillContexts.values()].includes(first.id),
      'SKILL_PREFIX_UNVERIFIED');
  }
  return {skill, rows: scoped.map(row => skillContexts.has(row.line) ? {...row, nativeMeta: 'skill_context'} : row)};
}

function qwenUsage(rows, requestIds, sid, product) {
  if (!requestIds.size || !Array.isArray(rows) || !rows.length) return null;
  if (rows.some(row => (row.session_id ?? sid) !== sid || (row.sessionId ?? sid) !== sid)) return null;
  const relevant = rows.filter(r => ['model.request.started', 'model.response.completed',
    'turn.started', 'turn.finished', 'input.prompt.submitted'].includes(r.type));
  const turns = new Set(relevant.filter(r => requestIds.has(r.request_id)).map(r => r.turn_id));
  if (turns.size !== 1 || ![...turns][0]) return null;
  const turn = relevant.filter(r => r.turn_id === [...turns][0]);
  const events = new Map();
  for (const row of turn) {
    const key = row.type + ':' + (row.type.startsWith('model.') ? row.request_id : '');
    if (!row.data || (events.has(key) && !same(events.get(key).data, row.data))) return null;
    events.set(key, row);
  }
  const started = events.get('turn.started:')?.data, submitted = events.get('input.prompt.submitted:')?.data;
  if (started?.is_subagent !== false || started?.is_meta || submitted?.is_subagent || submitted?.is_meta) return null;
  const requests = [...events.values()].filter(r => r.type === 'model.request.started');
  const responses = [...events.values()].filter(r => r.type === 'model.response.completed');
  if (!requests.length || requests.length !== responses.length
      || [...requestIds].some(id => !requests.some(r => r.request_id === id))
      || requests.some(r => !responses.some(v => v.request_id === r.request_id))) return null;
  const keys = ['input_tokens', 'output_tokens', 'cache_read_input_tokens'];
  const counts = data => keys.map(key => data?.[key]);
  const valid = data => counts(data).every(n => Number.isSafeInteger(n) && n >= 0)
    && data.cache_read_input_tokens <= data.input_tokens && data.input_tokens + data.output_tokens > 0;
  if (responses.some(r => r.data.provider !== 'qoder' || !valid(r.data))) return null;
  const total = keys.map(key => responses.reduce((n, r) => n + r.data[key], 0));
  const finished = events.get('turn.finished:')?.data;
  if (!valid(finished) || !same(total, counts(finished))) return null;
  if (product.usage && !same(total, [product.usage.prompt_tokens, product.usage.completion_tokens, product.usage.cached_tokens])) return null;
  return {input_tokens: total[0], output_tokens: total[1], cache_tokens: total[2], request_count: requests.length};
}

// QwenWork may stop appending to projects/*.jsonl while its local engine
// still records the turn. Replay the exact scoped DB rows emitted by wgui.
function qwenEngineRows(bytes, input) {
  const {product_report: product, diagnostics, prompt, report, guest_cwd: cwd} = input;
  const proof = product.engine_evidence;
  ensure(proof?.schema === 'qwenwork.engine-messages/v1' && proof.sha256 === sha(bytes)
    && same(product.native_files, ['native/messages.json'])
    && (diagnostics.answer_source === 'qwenwork_engine_sqlite'
      || (diagnostics.answer_source === undefined && product.schema_version === 1
        && diagnostics.task_timing?.submitted_at && product.workflow.actual_model === input.requested_model)),
    'ENGINE_PROOF_REQUIRED');
  const messages = JSON.parse(bytes.toString('utf8'));
  const start = Date.parse(report.accepted_at), end = Date.parse(report.finished_at);
  ensure(Array.isArray(messages) && messages.length >= 2 && Number.isSafeInteger(proof.send_started_ms)
    && Number.isSafeInteger(proof.session_updated_ms) && start <= proof.send_started_ms
    && proof.session_updated_ms <= end, 'ENGINE_BOUNDARY_INVALID');
  const ids = new Set(), rows = [];
  let previous = proof.send_started_ms;
  for (const [i, row] of messages.entries()) {
    const {id, session_id, time_created, data, parts} = row;
    ensure(session_id === product.session_id && typeof id === 'string' && id && !ids.has(id)
      && Number.isSafeInteger(time_created) && previous <= time_created && time_created <= proof.session_updated_ms
      && Array.isArray(parts) && data && (!data.sessionID || data.sessionID === session_id)
      && parts.every(p => p && (!p.sessionID || p.sessionID === session_id) && (!p.messageID || p.messageID === id))
      && (!data.path?.cwd || pathEqual(data.path.cwd, cwd)), 'ENGINE_OWNERSHIP_INVALID');
    ids.add(id);
    previous = time_created;
    const texts = parts.filter(p => p.type === 'text' && !p.synthetic && typeof p.text === 'string' && p.text.trim());
    const blocks = [];
    if (i === 0) {
      ensure(data.role === 'user' && canonical(texts.map(p => p.text).join('\n')) === canonical(prompt),
        'ENGINE_PROMPT_MISMATCH');
      blocks.push({type: 'text', text: prompt});
    } else {
      ensure(data.role === 'assistant' && data.parentID === messages[0].id && !data.error, 'ENGINE_PARENT_INVALID');
      if (texts.length) blocks.push({type: 'text', text: texts.map(p => p.text).join('\n\n')});
      for (const part of parts.filter(p => p.type === 'tool')) {
        const state = part.state;
        ensure(['completed', 'error'].includes(state?.status) && (state.output != null || state.error != null),
          'ENGINE_TOOL_UNFINISHED');
        blocks.push({type: 'tool_use', id: part.callID, name: part.tool, input: state.input},
          {type: 'tool_result', tool_use_id: part.callID, content: state.output ?? state.error, is_error: state.status === 'error'});
      }
      if (i === messages.length - 1) {
        const finish = data.finish ?? parts.findLast(p => p.type === 'step-finish')?.reason;
        ensure(finish === 'stop' && texts.length && !parts.some(p => p.type === 'tool'), 'ENGINE_TERMINAL_INVALID');
      }
    }
    // The whole export is one raw JSON line. Do not invent JSONL line offsets.
    const completed = data.time?.completed;
    if (completed != null) ensure(Number.isSafeInteger(completed) && completed >= time_created
      && completed <= proof.session_updated_ms, 'ENGINE_BOUNDARY_INVALID');
    rows.push({line: 1, value: {type: data.role, timestamp: time_created, completed,
      message: {content: blocks, model: data.modelID}}});
  }
  return rows;
}

// Guest v1 records menu readbacks and archives the unmodified main trace.
// Keep this separate from the legacy runtime patch and its own evidence.
function verifyDoubaoSelection(product, diagnostics, ownership, model, effort, cwd) {
  const w = product.workflow;
  ensure(w.model_selection_version === 1 && !('runtime_profile' in w)
    && product.native_status === 'completed' && product.session_id === diagnostics.session_id
    && ['assignment', 'new_session_user'].includes(product.ownership)
    && Array.isArray(product.native_files) && product.native_files.includes('native/trajectory.jsonl'),
    'RUNTIME_UNVERIFIED');
  ensure(pathEqual(w.selected_workspace, cwd) && w.selected_permission === '全部允许',
    'WORKFLOW_MISMATCH');
  ensure(typeof w.selected_model === 'string' && w.selected_model.trim().toLowerCase() === model.trim().toLowerCase(),
    'MODEL_READBACK_MISMATCH');
  const labels = new Map([['auto', '自动'], ['low', '低'], ['medium', '中'], ['high', '高'], ['xhigh', '极高'], ['max', '最高']]);
  ensure((w.reasoning ?? null) === effort && (!effort || w.selected_reasoning === (labels.get(effort) ?? effort)),
    'REASONING_UNVERIFIED');
  const path = win32.normalize(ownership.source_path ?? '').split('\\');
  ensure(/^[\w-]+$/.test(product.session_id) && path.at(-5) === product.session_id
    && path.at(-4) === 'agents' && path.at(-3) === product.agent_id
    && path.at(-2) === 'system' && path.at(-1) === 'trajectory.jsonl', 'FRESH_SESSION_REQUIRED');
}

function verifyAssignment(product, ownership, prompt, report) {
  ensure(product.native_files.includes('native/assignment.md') && typeof ownership.assignment === 'string',
    'ASSIGNMENT_REQUIRED');
  const text = canonical(ownership.assignment);
  const header = text.split('\n\n', 1)[0].split('\n');
  const fields = key => header.filter(line => line.startsWith('- ' + key + ': ')).map(line => line.slice(key.length + 4));
  const created = fields('Created');
  const when = Date.parse(created[0]);
  ensure(header[0] === '# Assignment' && same(fields('Role'), ['main']) && same(fields('Assigned by'), ['user'])
    && same(fields('Agent ID'), [product.agent_id]) && created.length === 1
    && when >= Date.parse(report.accepted_at) - 1000 && when <= Date.parse(report.finished_at) + 1000,
    'ASSIGNMENT_OWNERSHIP_INVALID');
  const turns = [...text.matchAll(/^## \[([^\]\n]+)\] 需求[ \t]*\n/gm)];
  ensure(turns.length === 1 && Date.parse(turns[0][1]) === when
    && canonical(text.slice(turns[0].index + turns[0][0].length)) === canonical(prompt), 'PROMPT_MISMATCH');
}

export function analyzeProduct(bytes, input) {
  const { product, identity, prompt, guest_cwd: cwd, requested_model: model, report,
    product_report: productReport, diagnostics, ownership } = input;
  ensure(['qwenwork', 'doubaowork'].includes(product), 'UNSUPPORTED');
  const adapter = `agentcube-${product}-native`;
  ensure(report?.schema_version === 2 && report.status === 'completed', 'CONTROLLER_NOT_COMPLETED');
  const engine = product === 'qwenwork' && productReport?.completion_source === 'qwenwork_engine_sqlite';
  ensure(productReport?.product_report === true && productReport.status === 'completed'
    && (engine || productReport.completion_source === `${product}_native_trace`), 'NATIVE_SOURCE_REQUIRED');
  ensure(pathEqual(productReport.workflow?.workspace, cwd) && productReport.workflow.model === model
    && productReport.workflow.permission === 'full_access', 'WORKFLOW_MISMATCH');
  const nativeDoubao = product === 'doubaowork' && 'model_selection_version' in productReport.workflow;
  const nativeQwen = product === 'qwenwork' && diagnostics?.instruction_sha256 === undefined
    && productReport.workflow.actual_model === model && productReport.schema_version === 1;
  // Recent native drivers omit the legacy hash. Require their timed submission
  // plus the exact native user turn or assignment below. Never ignore a bad hash.
  const sent = Date.parse(diagnostics?.task_timing?.submitted_at);
  ensure(diagnostics?.product === product && diagnostics.status === 'succeeded'
    && (diagnostics.instruction_sha256 !== undefined
      ? diagnostics.instruction_sha256 === sha(Buffer.from(prompt))
      : (nativeDoubao || nativeQwen) && sent >= Date.parse(report.accepted_at) && sent <= Date.parse(report.finished_at))
    && same(diagnostics.workflow, productReport.workflow), 'DISPATCH_UNVERIFIED');
  const effort = input.requested_effort === 'none' ? null : input.requested_effort ?? null;
  if (product === 'qwenwork' && effort != null) {
    // Known controllers use localized wire labels. A new ID may also
    // round-trip literally, but it still needs an independent verified readback.
    const expected = new Map([['low', '低'], ['auto', '自动'], ['high', '高']]).get(effort) ?? effort;
    const workflow = productReport.workflow;
    ensure(typeof expected === 'string' && workflow.actual_model === model
      && workflow.reasoning === expected && workflow.actual_reasoning === expected
      && workflow.reasoning_verified === true, 'REASONING_UNVERIFIED');
  }
  if (nativeDoubao) {
    verifyDoubaoSelection(productReport, diagnostics, ownership, model, effort, cwd);
  } else if (product === 'doubaowork') {
    ensure(productReport.workflow.runtime_profile === 'wildclawbench.doubaowork-runtime/v1'
      && productReport.workflow.prompt_transport === 'unchanged', 'RUNTIME_UNVERIFIED');
    ensure(typeof productReport.workflow.actual_model === 'string'
      && productReport.workflow.actual_model.replaceAll(' ', '').toLowerCase().startsWith(model.replaceAll(' ', '').toLowerCase()), 'MODEL_READBACK_MISMATCH');
    if ('prompt_verified_sha256' in productReport.workflow)
      ensure(productReport.workflow.prompt_verified_sha256 === sha(Buffer.from(prompt)), 'PROMPT_READBACK_UNVERIFIED');
    if (effort) {
      const expected = new Map([['low', '低'], ['medium', '中'], ['high', '高']]).get(effort) ?? effort;
      ensure(typeof expected === 'string' && productReport.workflow.reasoning === effort && productReport.workflow.reasoning_verified === true
        && productReport.workflow.actual_reasoning === expected
        && productReport.workflow.actual_model.split(/\s+/).at(-1) === productReport.workflow.actual_reasoning, 'REASONING_UNVERIFIED');
    }
  }
  const sid = productReport.session_id;
  if (product === 'doubaowork' && productReport.workflow.native_navigation) {
    const navigation = productReport.workflow.native_navigation;
    ensure(navigation.source === 'native-uia-document-url/v1' && navigation.conversation_id === sid
      && navigation.uri === `chrome://doubaowork-chat/chat/${sid}`
      && navigation.prompt_sha256 === sha(Buffer.from(prompt)), 'NAVIGATION_BINDING_MISMATCH');
  }
  ensure(typeof sid === 'string' && sid.length > 0 && ownership?.session_id === sid
    && (engine || (ownership.changed_count === 1 && ownership.fresh === true)), 'FRESH_SESSION_REQUIRED');
  ensure(ownership.raw_sha256 === sha(bytes), 'RAW_HASH_MISMATCH');
  const rows = engine ? qwenEngineRows(bytes, input) : bytes.toString('utf8').replace(/^\uFEFF/, '').split('\n')
    .map((line, i) => ({line: i + 1, text: line})).filter(r => r.text.trim())
    .map(r => ({line: r.line, value: JSON.parse(r.text)}));
  ensure(rows.length && rows.every(r => r.value && typeof r.value === 'object'), 'RAW_INVALID');
  let scoped = rows, promptKind = 'exact-native-user';
  if (engine) promptKind = 'qwenwork-engine-message';
  else if (product === 'qwenwork') {
    const turn = qwenTurn(rows, prompt, sid);
    scoped = turn.rows;
    if (turn.skill) promptKind = 'qwenwork-verified-skill-prefix';
  } else {
    const users = rows.filter(r => r.value.role === 'user');
    if (nativeDoubao && productReport.ownership === 'assignment')
      verifyAssignment(productReport, ownership, prompt, report);
    if (users.length) {
      ensure(users.length === 1, 'PROMPT_AMBIGUOUS');
      const actual = canonical(textOf(users[0].value.content));
      ensure(actual === canonical(prompt) || (!nativeDoubao && actual === canonical(prompt + deliveryHint)), 'PROMPT_MISMATCH');
      promptKind = actual === canonical(prompt) ? 'exact-native-user' : 'doubaowork-controller-delivery-hint';
      scoped = rows.slice(rows.indexOf(users[0]));
    } else if (nativeDoubao) {
      ensure(productReport.ownership === 'assignment', 'PROMPT_MISSING');
      promptKind = 'doubaowork-native-assignment';
    } else promptKind = 'fresh-session-controller-instruction-hash';
  }
  for (const {value} of scoped) if (value.cwd) ensure(pathEqual(value.cwd, cwd), 'WORKSPACE_MISMATCH');
  const events = [], calls = new Map(), results = new Map();
  const emit = (row, type, value) => {
    events.push({schema_id: 'urn:wildclawbench:schema:general-e2e:transcript-event:v1', schema_version: 1,
      identity, event_id: `native-L${row.line}-${events.length}`, sequence: events.length,
      occurred_at: stamp(row.value.timestamp), type,
      source: {adapter, raw_ref: `raw/${input.raw_name}#L${row.line}`, redacted: false}, ...value});
  };
  const call = (row, id, name, args) => {
    ensure(typeof id === 'string' && id && typeof name === 'string' && name && !calls.has(id), 'TOOL_CALL_INVALID');
    if (typeof args === 'string') { try { args = JSON.parse(args); } catch {} }
    calls.set(id, {call_id: id, call_sequence: events.length});
    emit(row, 'tool_call', {tool: {call_id: id, name, arguments: args}});
  };
  const result = (row, id, content, error) => {
    ensure(typeof id === 'string' && id && !results.has(id), 'TOOL_RESULT_INVALID');
    results.set(id, events.length);
    emit(row, 'tool_result', {content: textOf(content), tool: {call_id: id, result: content, status: error ? 'error' : 'unknown'}});
  };
  let final = null, finalRow = null;
  for (const row of scoped) {
    const r = row.value, role = product === 'qwenwork' ? r.type : r.role;
    const content = product === 'qwenwork' ? r.message?.content : r.content;
    const text = textOf(content);
    if (['user', 'assistant'].includes(role) && text) {
      if (product === 'qwenwork' && row.nativeMeta === 'skill_context')
        emit(row, 'status', {content: text, native_status: row.nativeMeta});
      else emit(row, `${role}_message`, {role, content: text});
    }
    if (role === 'assistant') {
      const blocks = product === 'qwenwork' ? (Array.isArray(content) ? content : []) : [];
      const toolCalls = product === 'qwenwork' ? blocks.filter(b => b.type === 'tool_use') : r.tool_calls ?? [];
      for (const b of toolCalls) call(row, b.id, b.name ?? b.function?.name, b.input ?? b.function?.arguments);
      if (toolCalls.length) { final = null; finalRow = null; }
      else if (text.trim()) { final = text.trim(); finalRow = row; }
    }
    if (product === 'qwenwork' && Array.isArray(content)) for (const b of content) {
      if (b.type === 'tool_result') result(row, b.tool_use_id, b.content, b.is_error);
      if (b.type === 'thinking' && b.thinking) emit(row, 'status', {content: b.thinking, native_status: 'reasoning'});
    }
    if (product === 'doubaowork' && role === 'tool') result(row, r.tool_call_id, content, r.is_error);
  }
  ensure(final && finalRow === scoped.at(-1), 'NATIVE_TERMINAL_MISSING');
  const missing = [];
  if ([...calls.keys()].some(id => !results.has(id)) || [...results.keys()].some(id => !calls.has(id))) missing.push('native-tool-trajectory-incomplete');
  if ([...calls].some(([id, c]) => results.has(id) && results.get(id) < c.call_sequence)) missing.push('native-tool-order-invalid');
  if (nativeDoubao) {
    const last = finalRow.value;
    ensure(!missing.length && !last.error && [undefined, null, 'completed', 'succeeded'].includes(last.status)
      && [undefined, null, 'stop', 'end_turn'].includes(last.finish_reason), 'NATIVE_TERMINAL_UNVERIFIED');
  }
  const started = product === 'qwenwork' ? stamp(scoped[0].value.timestamp) : report.accepted_at;
  const finished = engine ? stamp(finalRow.value.completed)
    : product === 'qwenwork' ? stamp(finalRow.value.timestamp) : report.finished_at;
  const elapsed = started && finished ? Date.parse(finished) - Date.parse(started) : null;
  ensure(elapsed === null || elapsed >= 0, 'TIMING_INVALID');
  const anchors = new Set(scoped.map(r => r.value.requestTokenAnchor?.requestId).filter(Boolean));
  const usage = product === 'qwenwork' ? qwenUsage(input.usage_rows, anchors, sid, productReport) : null;
  const metric = (value, basis) => ({value, status: value == null ? 'unavailable' : 'observed', basis});
  const terminal = productReport.workflow.native_terminal;
  if (product === 'doubaowork' && terminal) ensure(terminal.source === 'native-uia-completion-footer/v1'
    && terminal.conversation_id === sid && Number.isSafeInteger(terminal.agent_duration_seconds)
    && terminal.agent_duration_seconds >= 0, 'NATIVE_TIMING_UNVERIFIED');
  const agentSeconds = product === 'qwenwork' && elapsed != null ? elapsed / 1000
    : product === 'doubaowork' && terminal ? terminal.agent_duration_seconds : null;
  const metrics = {usage: {
    input_tokens: metric(usage?.input_tokens ?? null, 'bound QwenWork session segments reconciled with turn.finished'),
    output_tokens: metric(usage?.output_tokens ?? null, 'bound QwenWork session segments reconciled with turn.finished'),
    total_tokens: metric(usage ? usage.input_tokens + usage.output_tokens : null, 'input plus output'),
    cache_read_input_tokens: metric(usage?.cache_tokens ?? null, 'bound request cache usage'),
    cache_creation_input_tokens: metric(null, 'not exposed'), reasoning_output_tokens: metric(null, 'not exposed')},
    requests: {request_count: metric(usage?.request_count ?? null, 'bound reconciled model request IDs'), request_attempt_count: metric(null, 'not exposed')},
    tools: {call_count: metric(missing.length ? null : calls.size, 'unique native tool IDs with paired results')},
    timing: {duration_seconds: metric(product === 'doubaowork' && elapsed != null ? elapsed / 1000 : null, 'controller accepted_at to finished_at on same clock'),
      agent_duration_seconds: metric(agentSeconds, product === 'doubaowork' && terminal
        ? 'native completion footer scoped to the acknowledged conversation'
        : 'native user to terminal timestamps; no synthetic ATIF timestamps')}};
  if (product === 'doubaowork') for (const field of Object.values(metrics.usage)) field.basis = 'DoubaoWork does not expose token usage';
  const nativeModels = [...new Set(scoped.map(r => r.value.message?.model ?? r.value.model).filter(Boolean))];
  return {schema: 'wildclawbench.agentcube-product-native-binding/v1', adapter, identity,
    session: {session_id: sid, thread_id: null, turn_id: sid, cwd, lifecycle_generation: null},
    actual_model: model, native_model: nativeModels.length === 1 ? nativeModels[0] : null,
    model_verification: 'controller-native-menu-readback', reasoning_effort: effort,
    prompt_sha256: sha(Buffer.from(prompt)), prompt_transport: {kind: promptKind}, raw_sha256: sha(bytes),
    user_line: scoped[0].line, terminal_line: finalRow.line, native_event_count: rows.length,
    filtered_native_event_count: rows.length - scoped.length, events, calls: [...calls].map(([id, c]) => ({...c, result_sequence: results.get(id)})),
    missing, final_response: final, usage, native_started_at: started, native_finished_at: finished,
    native_duration_ms: agentSeconds == null ? null : agentSeconds * 1000,
    native_resources: {metrics, collection: {warnings: usage ? [] : [`${product}-token-usage-unavailable`]}},
    controller_binding: {product, product_report: productReport, diagnostics, ownership, usage_rows: input.usage_rows ?? []}};
}

export async function verifyAgentCubeProduct({unitRoot, traceRoot, index, stateBytes, record}) {
  const state = JSON.parse(stateBytes), bound = state.native_binding;
  ensure(['qwenwork', 'doubaowork'].includes(state.unit?.harness)
    && bound?.adapter === `agentcube-${state.unit.harness}-native` && index.adapter?.id === bound.adapter, 'ARCHIVE_PROFILE');
  const safeRead = async (root, ref) => {
    const path = resolve(root, ref), rel = relative(root, path);
    ensure(!isAbsolute(rel) && rel !== '..' && !rel.startsWith('../') && !(await lstat(path)).isSymbolicLink(), 'ARCHIVE_PATH');
    return readFile(path);
  };
  ensure(index.raw_trace?.length === 1, 'ARCHIVE_RAW_AMBIGUOUS');
  const raw = await safeRead(traceRoot, index.raw_trace[0].path);
  const prompt = (await safeRead(unitRoot, record.prompt?.effective_file ?? relative(unitRoot, resolve(traceRoot, '../execution/PROMPT.md')))).toString('utf8');
  const replay = analyzeProduct(raw, {identity: record.identity, prompt, guest_cwd: bound.session.cwd,
    requested_model: state.unit.model, requested_effort: state.unit.reasoning_effort, report: state.report, raw_name: index.raw_trace[0].path.split('/').at(-1), ...bound.controller_binding});
  ensure(replay.raw_sha256 === bound.raw_sha256 && same(replay.session, bound.session)
    && replay.prompt_sha256 === bound.prompt_sha256 && replay.final_response === bound.final_response
    && same(replay.native_resources, bound.native_resources) && !replay.missing.length, 'ARCHIVE_REPLAY_DRIFT');
  const transcript = (await safeRead(traceRoot, index.transcript.path)).toString('utf8').trim().split('\n').map(JSON.parse);
  ensure(same(transcript, replay.events), 'ARCHIVE_TRANSCRIPT_DRIFT');
  ensure((await safeRead(unitRoot, record.evidence.final_response_path)).toString('utf8') === replay.final_response, 'ARCHIVE_FINAL_DRIFT');
  const cleanup = state.process_cleanup;
  ensure(cleanup?.success === true && cleanup.phase === 'completed' && cleanup.after?.length === 0
    && cleanup.quiet_observed_milliseconds >= 5000 && pathEqual(cleanup.workspace, bound.session.cwd), 'ARCHIVE_CLEANUP');
  return {status: 'PASS', adapter: bound.adapter};
}
