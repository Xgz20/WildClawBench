import { createHash } from 'node:crypto';
import { readFile, lstat } from 'node:fs/promises';
import { resolve, relative, isAbsolute, win32 } from 'node:path';

function requireValue(condition, code) {
  if (!condition) throw new Error(code);
}

function canonical(value) {
  if (Array.isArray(value)) return value.map(canonical);
  if (value && typeof value === 'object') {
    return Object.fromEntries(Object.keys(value).sort().map(key => [key, canonical(value[key])]));
  }
  return value;
}

const same = (left, right) => JSON.stringify(canonical(left)) === JSON.stringify(canonical(right));
const sha = bytes => createHash('sha256').update(bytes).digest('hex');

function nativeToolItems(rows, turnId) {
  const calls = [], results = [], callIds = new Set(), resultIds = new Set();
  let previousSearch;
  for (const [position, row] of rows.entries()) {
    if (row.type !== 'response_item') continue;
    const item = row.payload || {}, kind = item.type;
    if (['function_call', 'custom_tool_call', 'tool_search_call'].includes(kind)) {
      requireValue(typeof item.call_id === 'string' && item.call_id && !callIds.has(item.call_id), 'AGENTCUBE_TOOL_CALL_ID_INVALID');
      let args = item.arguments ?? item.input, name = item.name;
      if (kind === 'tool_search_call') {
        requireValue(item.execution === 'client' && args && typeof args === 'object' && !Array.isArray(args), 'AGENTCUBE_TOOL_SEARCH_CALL_INVALID');
        name = 'tool_search';
        previousSearch = { position, callId: item.call_id, turnId: item.internal_chat_message_metadata_passthrough?.turn_id };
      }
      if (typeof args === 'string') { try { args = JSON.parse(args); } catch {} }
      if (typeof item.namespace === 'string' && item.namespace.startsWith('mcp__')) {
        requireValue(/^mcp__[A-Za-z0-9_]+$/.test(item.namespace), 'AGENTCUBE_TOOL_NAMESPACE_INVALID');
        if (typeof name === 'string' && !name.startsWith('mcp__')) name = item.namespace + '__' + name;
      }
      callIds.add(item.call_id);
      calls.push({ ...item, name, arguments: args });
    } else if (['function_call_output', 'custom_tool_call_output', 'tool_search_output'].includes(kind)) {
      let callId = item.call_id, output = item.output;
      // Independently replay ACode's adjacent parser failure without altering
      // the native evidence or accepting an arbitrary unbound output.
      if (kind === 'function_call_output' && callId === '' && previousSearch
          && typeof output === 'string' && output.startsWith('failed to parse tool_search arguments: ')
          && previousSearch.position + 1 === position && previousSearch.turnId === turnId
          && item.internal_chat_message_metadata_passthrough?.turn_id === turnId) callId = previousSearch.callId;
      requireValue(typeof callId === 'string' && callId && !resultIds.has(callId), 'AGENTCUBE_TOOL_RESULT_ID_INVALID');
      if (kind === 'tool_search_output') {
        const tools = item.tools;
        requireValue(item.execution === 'client' && item.status === 'completed' && item.output == null
          && Array.isArray(tools) && tools.every(tool => tool?.type === 'function'
            && typeof tool.name === 'string' && tool.name && tool.parameters
            && typeof tool.parameters === 'object' && !Array.isArray(tool.parameters))
          && new Set(tools.map(tool => tool.name)).size === tools.length
          && calls.some(call => call.call_id === callId && call.name === 'tool_search'), 'AGENTCUBE_TOOL_SEARCH_OUTPUT_INVALID');
        output = { tools };
      }
      resultIds.add(callId);
      results.push({ ...item, call_id: callId, output });
    }
  }
  return { calls, results };
}

export function mcpCallableMatches(name, server, tool) {
  if (![name, server, tool].every(value => typeof value === 'string' && value.length)) return false;
  if (server === 'acode' && name === tool && (['list_mcp_resources', 'list_mcp_resource_templates'].includes(tool) || /^astron_browser_[a-z_]+$/.test(tool))) return true;
  if (name.startsWith(`mcp__${server}__`) && name.endsWith(`__${tool}`)) return true;
  if (server !== 'acode_apps' || name.length !== 64 || !/^[A-Za-z0-9_]+$/.test(tool)) return false;
  const match = /^mcp__acode_apps__(connector_[A-Za-z0-9_]+)__(.+)$/.exec(name);
  if (!match) return false;
  const connector = match[1], namespace = `${server}__${connector}`;
  const prefix = `mcp__${namespace}__`;
  if ((prefix + tool).length <= 64) return false;
  const identity = [server, namespace, connector, tool, tool].join('\0');
  const suffix = '_' + createHash('sha1').update(identity, 'ascii').digest('hex').slice(0, 12);
  const keep = 64 - prefix.length - suffix.length;
  return keep >= 1 && name === prefix + tool.slice(0, keep) + suffix;
}

async function child(root, name) {
  requireValue(typeof name === 'string' && name && !name.includes('\\'), 'AGENTCUBE_PATH_INVALID');
  const path = resolve(root, name);
  const rel = relative(resolve(root), path);
  requireValue(rel && !rel.startsWith('..') && !isAbsolute(rel), 'AGENTCUBE_PATH_ESCAPE');
  requireValue((await lstat(path)).isFile(), 'AGENTCUBE_FILE_INVALID');
  return readFile(path);
}

function workspaceProcessesVerified(processes, workspace) {
  if (typeof workspace !== 'string' || !win32.isAbsolute(workspace)) return false;
  const workspacePath = win32.normalize(workspace).toLowerCase();
  const candidates = new Map();
  for (const process of processes) {
    if (!Number.isSafeInteger(process?.pid) || process.pid <= 0 || candidates.has(process.pid)
        || !Number.isSafeInteger(process.parent_pid) || process.parent_pid < 0 || process.parent_pid === process.pid
        || typeof process.name !== 'string' || process.name.toLowerCase() === 'astudio.exe'
        || typeof process.path !== 'string' || !win32.isAbsolute(process.path)
        || win32.basename(process.path).toLowerCase() !== process.name.toLowerCase()
        || typeof process.created !== 'string' || !Number.isFinite(Date.parse(process.created))) return false;
    candidates.set(process.pid, process);
  }
  const owned = new Set();
  for (const process of candidates.values()) {
    const command = (typeof process.command === 'string' ? process.command : '')
      .replaceAll('/', '\\').toLowerCase();
    let offset = command.indexOf(workspacePath);
    while (offset >= 0) {
      const preceding = command[offset - 1];
      const following = command[offset + workspacePath.length];
      if ((!preceding || /["'= \t]/.test(preceding)) && (!following || /[\\ "'\t]/.test(following))) {
        owned.add(process.pid);
        break;
      }
      offset = command.indexOf(workspacePath, offset + workspacePath.length);
    }
  }
  let size;
  do {
    size = owned.size;
    for (const process of candidates.values()) {
      if (owned.has(process.parent_pid)) owned.add(process.pid);
    }
  } while (size !== owned.size);
  return owned.size === candidates.size;
}

// Recompute equivalence from frozen bytes, not the controller's normalized transcript.
const bareRepository = /(?:^|(?<=[\s：，。；、（“‘【《"'`(<\[]))github\.com\/(?=[A-Za-z0-9][A-Za-z0-9-]*\/[A-Za-z0-9_.-]*[A-Za-z0-9_]\.?(?:$|[\s，。；、：）”’】》,;"'`)\]>]))/gu;
const normalizePrompt = text => text.replaceAll('\r\n', '\n').replace(/^\n+|\n+$/g, '');

async function verifyEffectivePrompt(unitRoot, record, transport, actual) {
  const code = 'AGENTCUBE_NATIVE_PROMPT_MISMATCH';
  const actualHash = sha(Buffer.from(actual));
  requireValue(transport.native_message_sha256 === actualHash
    && transport.effective_prompt_sha256 === record.prompt.sha256, code);
  if (actualHash === record.prompt.sha256) {
    requireValue(transport.status === 'exact' && transport.kind === 'plain-text'
      && transport.decoded_text_sha256 === actualHash && same(transport.transforms, []), code);
    return;
  }
  const taskId = record.identity.task_id;
  requireValue(typeof taskId === 'string' && /^[A-Za-z0-9_.-]+$/.test(taskId) && !['.', '..'].includes(taskId), code);
  const frozen = await child(unitRoot, 'execution/tasks/' + taskId + '/PROMPT.md');
  requireValue(sha(frozen) === record.prompt.sha256 && transport.status === 'equivalent', code);
  const expected = frozen.toString('utf8'), target = normalizePrompt(expected), value = normalizePrompt(actual);
  let decoded = actual;
  const transforms = [];
  if (value !== target && value.startsWith('<pasted_text>') && value.endsWith('</pasted_text>')) {
    const body = value.slice('<pasted_text>'.length, -'</pasted_text>'.length);
    let entries;
    try { entries = JSON.parse(body); } catch {}
    // JSON.parse alone would silently keep the last duplicate text key.
    requireValue(Array.isArray(entries) && entries.length === 1 && typeof entries[0]?.text === 'string'
      && Object.keys(entries[0]).length === 1
      && body.match(/"(?:[^"\\]|\\.)*"/gu)?.length === 2, code);
    decoded = entries[0].text;
    transforms.push('pasted_text');
    requireValue(transport.kind === 'astudio-single-pasted-text-json', code);
  } else {
    requireValue(transport.kind === 'plain-text', code);
  }
  const text = normalizePrompt(decoded);
  requireValue(transport.decoded_text_sha256 === sha(Buffer.from(decoded)) && text.trim(), code);
  if (decoded !== expected && (decoded !== text || expected !== target)) transforms.push('line_endings');
  if (text !== target) {
    requireValue(!text.includes('\ufffc') && text === target.replace(bareRepository, 'https://github.com/'), code);
    transforms.push('github_https');
  }
  requireValue(same(transport.transforms, transforms), code);
}

/** Replay the remote profile independently from the execution controller. */
export async function verifyAgentCubeNative({ unitRoot, traceRoot, index, stateBytes, record }) {
  const state = JSON.parse(stateBytes.toString('utf8'));
  requireValue(state.schema === 'wildclawbench.agentcube-execution-proof/v1'
    && index.adapter?.id === 'agentcube-astudio-native'
    && state.unit?.backend === 'agentcube' && state.unit?.harness === 'astronstudio', 'AGENTCUBE_PROFILE_INVALID');
  requireValue(same(state.identity, record.identity) && same(index.identity, record.identity), 'AGENTCUBE_IDENTITY_MISMATCH');
  const proof = await child(traceRoot, 'bindings/execution-proof.json');
  requireValue(sha(proof) === sha(stateBytes), 'AGENTCUBE_PROOF_STATE_MISMATCH');
  const recoverySchema = 'wildclawbench.agentcube-native-terminal-recovery/v1';
  const recovered = state.report?.schema === recoverySchema;
  requireValue((state.report?.schema_version === 2 || recovered)
    && state.report?.status === 'completed', 'AGENTCUBE_TERMINAL_UNVERIFIED');
  if (recovered) {
    const recovery = state.native_terminal_recovery;
    requireValue(recovery?.schema === recoverySchema && recovery.post_task_collection_only === true
      && recovery.semantic_intervention_count === 0
      && state.report.controller_run_report_available === false
      && state.report.terminal_source === 'original-native-task_complete'
      && state.report.sut_prompt_repeated === false, 'AGENTCUBE_RECOVERY_SOURCE_INVALID');
    const archive = await child(traceRoot, recovery.capsule);
    const manifest = JSON.parse(await child(traceRoot, recovery.source_manifest));
    const post = JSON.parse(await child(traceRoot, recovery.post_cleanup));
    requireValue(sha(archive) === recovery.capsule_sha256 && sha(archive) === state.report.capsule_sha256
      && post.original_archive_sha256 === sha(archive)
      && manifest.schema === 'astudio.original-session-readonly-recovery/v1'
      && post.schema === 'astudio.original-session-post-task-cleanup/v1'
      && manifest.sut_prompt_repeated === false && post.sut_prompt_repeated === false
      && manifest.application_restarted === false && manifest.quiet_observed_milliseconds >= 5000
      && same(post.cleanup, state.process_cleanup), 'AGENTCUBE_RECOVERY_PROOF_INVALID');
    requireValue([manifest, post].every(value => value.session_id === state.session_id
      && value.original_execution_attempt === record.identity.attempt_id)
      && state.report.session_id === state.session_id
      && state.report.attempt_id === record.identity.attempt_id, 'AGENTCUBE_RECOVERY_IDENTITY_MISMATCH');
    requireValue(Array.isArray(manifest.files) && manifest.files.length > 0
      && Array.isArray(post.files) && post.files.length === manifest.files.length
      && new Set(manifest.files.map(f => f.path)).size === manifest.files.length,
      'AGENTCUBE_RECOVERY_FILES_INVALID');
    const originals = manifest.files.filter(f => f.path.startsWith('native/'));
    requireValue(originals.length === 1 && index.raw_trace?.length === 1
      && originals[0].sha256 === index.raw_trace[0].sha256
      && originals[0].size === index.raw_trace[0].size, 'AGENTCUBE_RECOVERY_NATIVE_MISMATCH');
    for (const file of manifest.files) {
      const after = post.files.filter(f => f.path === file.path);
      requireValue(after.length === 1 && after[0].sha256 === file.sha256
        && after[0].size === file.size, 'AGENTCUBE_RECOVERY_POST_FILE_DRIFT');
      if (file.path.startsWith('workspace/project/')) {
        const bytes = await child(unitRoot, record.candidate.path + '/' + file.path.slice('workspace/project/'.length));
        requireValue(bytes.length === file.size && sha(bytes) === file.sha256, 'AGENTCUBE_RECOVERY_CANDIDATE_DRIFT');
      } else requireValue(file.path.startsWith('native/'), 'AGENTCUBE_RECOVERY_FILE_SCOPE');
    }
  }
  const cleanup = state.process_cleanup;
  requireValue(cleanup?.schema === 'wildclawbench.agentcube-process-cleanup/v1'
    && cleanup.phase === 'completed' && cleanup.supported === true && cleanup.success === true
    && Array.isArray(cleanup.before)
    && Array.isArray(cleanup.after) && cleanup.after.length === 0
    && cleanup.quiet_observed_milliseconds >= 5000, 'AGENTCUBE_CLEANUP_UNVERIFIED');
  const root = cleanup.before.find(item => item.pid === cleanup.root_pid);
  const alreadyExited = cleanup.disposition === 'already_exited'
    && cleanup.root_pid === null && (cleanup.before.length === 0
      || (cleanup.platform === 'win32' && cleanup.late_process_detected === false
        && (cleanup.additional_targets === undefined
          || (Array.isArray(cleanup.additional_targets) && cleanup.additional_targets.length === 0))
        && workspaceProcessesVerified(cleanup.before, cleanup.workspace)));
  requireValue(alreadyExited || (root?.name?.toLowerCase() === 'astudio.exe' && root.path && root.created),
    'AGENTCUBE_PROCESS_ROOT_INVALID');
  requireValue(state.native_binding && same(state.native_binding.session.cwd, record.session?.cwd)
    && win32.normalize(cleanup.workspace).toLowerCase() === win32.normalize(record.session.cwd).toLowerCase(), 'AGENTCUBE_WORKSPACE_MISMATCH');
  requireValue(index.raw_trace?.length === 1, 'AGENTCUBE_NATIVE_SOURCE_AMBIGUOUS');
  const rawRef = index.raw_trace[0];
  const raw = await child(traceRoot, rawRef.path);
  requireValue(sha(raw) === rawRef.sha256 && raw.length === rawRef.size
    && sha(raw) === state.native_binding.raw_sha256, 'AGENTCUBE_RAW_DRIFT');
  const rows = raw.toString('utf8').split(/\r?\n/).filter(Boolean).map(JSON.parse);
  const headers = rows.filter(item => item.type === 'session_meta').map(item => item.payload);
  const contexts = rows.filter(item => item.type === 'turn_context').map(item => item.payload);
  const users = rows.filter(item => item.type === 'event_msg' && item.payload?.type === 'user_message').map(item => item.payload);
  const terminals = rows.filter(item => item.type === 'event_msg' && item.payload?.type === 'task_complete').map(item => item.payload);
  requireValue(headers.length === 1 && headers[0].id === record.session.session_id && contexts.length > 0
    && contexts.every(item => item.turn_id === record.session.turn_id
      && win32.normalize(item.cwd).toLowerCase() === win32.normalize(record.session.cwd).toLowerCase())
    && users.length === 1 && (!Object.hasOwn(users[0], 'turn_id') || users[0].turn_id === record.session.turn_id)
    && terminals.length === 1 && terminals[0].turn_id === record.session.turn_id,
  'AGENTCUBE_NATIVE_BINDING_INVALID');
  const decodeModel = value => value.startsWith('builtin/')
    ? Buffer.from(value.slice('builtin/'.length), 'base64').toString('utf8') : value;
  let modelMatches;
  if (state.unit.custom_model) {
    const aliases = new Set(contexts.map(item => item.model));
    const alias = [...aliases][0];
    const pattern = state.unit.reasoning_effort == null
      ? /^custom\/([A-Za-z0-9+/_-]{48})\/1\/([A-Za-z0-9+/_-]+={0,2})$/
      : /^custom\/([A-Za-z0-9+/_-]{48})\/[1-9][0-9]*\/([A-Za-z0-9+/_-]+={0,2})$/;
    const encoded = typeof alias === 'string' && alias.match(pattern);
    const provider = encoded && Buffer.from(encoded[1], 'base64').toString('utf8');
    const model = encoded && Buffer.from(encoded[2], 'base64');
    const standard = encoded && encoded[2].replace(/-/g, '+').replace(/_/g, '/');
    const canonical = model && model.toString('base64');
    modelMatches = state.unit.custom_model.api_format === 'openai_response'
      && aliases.size === 1 && alias === state.native_binding.native_model
      && /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(provider)
      && (standard === canonical || standard === canonical.replace(/=+$/, ''))
      && model.equals(Buffer.from(state.unit.model, 'utf8'))
      && record.model.actual_id === state.unit.model;
  } else {
    const mapping = state.native_builtin_model;
    if (mapping) requireValue(state.unit.harness === 'astronstudio' && mapping.name === state.unit.model
      && typeof mapping.slug === 'string' && /^[A-Za-z0-9_.-]{1,128}$/.test(mapping.slug), 'AGENTCUBE_MODEL_BINDING_MISMATCH');
    const expected = state.unit.model.toLowerCase() === 'auto' ? 'astronclaw-auto' : mapping?.slug ?? state.unit.model;
    const actual = [...new Set(contexts.map(item => decodeModel(String(item.model || ''))))];
    const recorded = record.model.actual_id?.toLowerCase() === 'auto' ? 'astronclaw-auto' : record.model.actual_id;
    modelMatches = actual.length === 1 && actual[0].toLowerCase() === expected.toLowerCase()
      && String(recorded).toLowerCase() === actual[0].toLowerCase();
  }
  requireValue(record.session.verified === true && record.session.thread_id === null
    && modelMatches && record.model.requested_id === state.unit.model, 'AGENTCUBE_MODEL_BINDING_MISMATCH');
  if (state.unit.reasoning_effort != null) {
    requireValue(contexts.every(item => String(item.effort).toLowerCase() === state.unit.reasoning_effort.toLowerCase())
      && String(record.model.reasoning_effort).toLowerCase() === state.unit.reasoning_effort.toLowerCase(),
    'AGENTCUBE_REASONING_BINDING_MISMATCH');
  }
  let promptText = users[0].message;
  requireValue(typeof promptText === 'string', 'AGENTCUBE_NATIVE_PROMPT_MISMATCH');
  const transport = state.native_binding.prompt_transport;
  requireValue(record.prompt.sha256 === state.prompt_sha256, 'AGENTCUBE_NATIVE_PROMPT_MISMATCH');
  if (transport?.profile === 'astudio-effective-prompt/v1') {
    await verifyEffectivePrompt(unitRoot, record, transport, promptText);
  } else if (sha(Buffer.from(promptText, 'utf8')) !== record.prompt.sha256) {
    // 独立重放长粘贴传输，不信任执行器自报的解码结果，也不改写原始消息。
    const opening = '<pasted_text>\n', closing = '\n</pasted_text>';
    requireValue(transport?.kind === 'astudio-single-pasted-text-json'
      && transport.native_message_sha256 === sha(Buffer.from(promptText, 'utf8'))
      && promptText.startsWith(opening) && promptText.endsWith(closing), 'AGENTCUBE_NATIVE_PROMPT_MISMATCH');
    let entries;
    try { entries = JSON.parse(promptText.slice(opening.length, -closing.length)); } catch {}
    requireValue(Array.isArray(entries) && entries.length === 1 && entries[0]
      && Object.keys(entries[0]).length === 1 && typeof entries[0].text === 'string', 'AGENTCUBE_NATIVE_PROMPT_MISMATCH');
    promptText = entries[0].text;
    requireValue(transport.decoded_text_sha256 === sha(Buffer.from(promptText, 'utf8')), 'AGENTCUBE_NATIVE_PROMPT_MISMATCH');
    requireValue(sha(Buffer.from(promptText, 'utf8')) === record.prompt.sha256, 'AGENTCUBE_NATIVE_PROMPT_MISMATCH');
  }
  const transcript = (await child(traceRoot, index.transcript.path)).toString('utf8').split(/\r?\n/).filter(Boolean).map(JSON.parse);
  const { calls, results } = nativeToolItems(rows, record.session.turn_id);
  const mcpEnds = rows.filter(item => item.type === 'event_msg' && item.payload?.type === 'mcp_tool_call_end').map(item => item.payload);
  for (const end of mcpEnds) {
    const call = calls.find(item => item.call_id === end.call_id);
    const invocation = end.invocation || {};
    let args = call?.arguments ?? call?.input;
    if (typeof args === 'string') { try { args = JSON.parse(args); } catch {} }
    requireValue(call && results.some(item => item.call_id === end.call_id)
      && mcpCallableMatches(call.name, invocation.server, invocation.tool)
      && same(args, invocation.arguments),
    'AGENTCUBE_MCP_INVOCATION_MISMATCH');
  }
  const normalizedCalls = transcript.filter(item => item.type === 'tool_call');
  const normalizedResults = transcript.filter(item => item.type === 'tool_result');
  requireValue(calls.length === normalizedCalls.length && results.length === normalizedResults.length
    && calls.length === results.length && index.calls?.length === calls.length, 'AGENTCUBE_TOOL_COVERAGE_MISMATCH');
  for (const call of calls) {
    const found = normalizedCalls.filter(item => item.tool?.call_id === call.call_id);
    let args = call.arguments ?? call.input;
    if (typeof args === 'string') { try { args = JSON.parse(args); } catch {} }
    const observedName = found[0]?.tool.name;
    const webFetchAlias = call.name === 'mcp__acode__astron_web_fetch' && observedName === 'astron_web_fetch';
    requireValue(found.length === 1 && (observedName === call.name || webFetchAlias)
      && same(found[0].tool.arguments, args), 'AGENTCUBE_TOOL_CALL_MISMATCH');
  }
  for (const result of results) {
    const found = normalizedResults.filter(item => item.tool?.call_id === result.call_id);
    requireValue(found.length === 1 && same(found[0].tool.result, result.output), 'AGENTCUBE_TOOL_RESULT_MISMATCH');
  }
  const final = await child(unitRoot, record.evidence.final_response_path);
  requireValue(final.toString('utf8') === terminals[0].last_agent_message, 'AGENTCUBE_FINAL_RESPONSE_MISMATCH');
  return { profile: 'agentcube-astudio-native/v1', verified: true, native_tool_calls: calls.length };
}
