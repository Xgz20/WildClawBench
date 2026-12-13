import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from src.utils import judge_shim
from src.cli_scoring import score, desktop_judge, scoring_transcript, verify_desktop_candidate
from src.e2e.artifacts import inventory
from src.e2e.common import atomic_json, digest
from src.utils import declared_rule_review
from src.utils.scoring_deadline import limit_scoring_timeout


class CliScoringTests(unittest.TestCase):
    def test_desktop_rule_review_checkpoint_skips_only_the_matching_valid_batch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, output, previous = root / 'source', root / 'score', root / 'prior'
            later, other_template = root / 'later', root / 'other-template'
            (source / 'workspace').mkdir(parents=True)
            atomic_json(source / 'task.json', {'task_id': 'review-fixture'})
            (source / 'transcript.jsonl').write_text('{"role":"assistant","content":"done"}\n')
            manifest = {'image': 'fixture', 'files': inventory(source)}
            atomic_json(source / 'manifest.json', manifest)
            config = {'transport': 'agentcube-desktop', 'harness': 'astudio', 'model': 'fixture',
                      'reasoning_effort': 'high', 'template': 'windows-fixture', 'timeout_seconds': 10,
                      'selected_scoring_template': True}
            old_config = {key: value for key, value in config.items() if key != 'selected_scoring_template'}
            atomic_json(previous / 'result.json', {
                'schema': 'wildclawbench.cli-score/v1', 'source_manifest_sha256': digest(manifest),
                'config': {**old_config, 'timeout_seconds': 5},
            })
            for path, profile in ((later, config), (other_template, {**config, 'template': 'different'})):
                atomic_json(path / 'result.json', {'schema': 'wildclawbench.cli-score/v1',
                    'source_manifest_sha256': digest(manifest), 'config': profile})
            review = {'profile': declared_rule_review.HR_PROFILE, 'contexts': {'one': {}}}
            message = {'role': 'user', 'content': '复核\n' + json.dumps(review)}
            response = json.dumps({'decisions': [
                {'context_id': 'one', 'status': 'judged', 'passed': True,
                 'reason': '符合证据', 'evidence_locations': ['表 A1']},
            ]})
            audit = previous / 'rule-review/attempt'
            envelope = {'request': {'model': 'fixture', 'messages': [message]},
                        'candidate_text': response, 'response': {'finish_reason': 'stop'}}
            atomic_json(audit / 'judge-envelope-0001.json', {'envelope': envelope, 'error': ''})
            # Even an exact request must be called again if its old response does not validate.
            next_message = {**message, 'content': '另一批\n' + json.dumps(review)}
            atomic_json(audit / 'judge-envelope-0002.json', {
                'envelope': {**envelope, 'request': {'model': 'fixture', 'messages': [next_message]},
                             'candidate_text': '{"decisions":[]}'}, 'error': '',
            })
            later_message = {**message, 'content': '后续复核\n' + json.dumps(review)}
            for path, scoped_message in ((later, later_message), (other_template, next_message)):
                atomic_json(path / 'rule-review/attempt/judge-envelope-0001.json', {
                    'envelope': {**envelope, 'request': {'model': 'fixture', 'messages': [scoped_message]}}, 'error': '',
                })

            def grader(**_kwargs):
                with patch.dict('os.environ', {'WCB_JUDGE_CHANNEL': str(output / 'channel')}):
                    judge = judge_shim.OpenAI().chat.completions
                    first = judge.create(model='fixture', messages=[message])
                    second = judge.create(model='fixture', messages=[next_message])
                    third = judge.create(model='fixture', messages=[later_message])
                self.assertEqual(first.choices[0].message.content, response)
                self.assertEqual(second.choices[0].message.content, '{"fresh":true}')
                self.assertEqual(third.choices[0].message.content, response)
                return {'overall_score': 1.0}

            with patch.dict('os.environ', {}), patch('src.cli_scoring.docker'), \
                    patch('src.utils.grading.run_grading', side_effect=grader), \
                    patch('src.cli_scoring.desktop_judge', return_value='{"fresh":true}') as fresh:
                score(source, output, config, rule_review_checkpoint=[other_template, later, previous])
            fresh.assert_called_once()
            receipt = json.loads((output / 'result.json').read_text())['scoring']
            self.assertEqual((receipt['judge_call_count'], receipt['rule_review_reused_count']), (1, 2))
            self.assertEqual({json.loads(path.read_text())['previous']
                              for path in (output / 'rule-review-reused').glob('*.json')},
                             {str(previous), str(later)})

    def test_rule_review_batches_share_one_scoring_deadline(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, output = root / 'source', root / 'score'
            (source / 'workspace').mkdir(parents=True)
            task = {'task_id': 'review-fixture', 'automated_checks': 'fixture'}
            atomic_json(source / 'task.json', task)
            (source / 'transcript.jsonl').write_text('{"role":"assistant","content":"done"}\n')
            atomic_json(source / 'manifest.json', {'image': 'fixture', 'files': inventory(source)})
            contexts = [{'text': 'a' * 32_000 + str(index)} for index in range(3)]
            profile = declared_rule_review.HR_PROFILE
            discovered = {'contexts': {declared_rule_review.digest(context): context for context in contexts},
                          'profile': profile, 'provisional_scores_published': False}
            clock, budgets = [0.0], []
            rule_steps = []

            def rule(*args, rule_review_configuration):
                rule_steps.append(rule_review_configuration['mode'])
                return discovered, ''

            def review(*args, **kwargs):
                with patch.dict('os.environ', {'WCB_JUDGE_CHANNEL': str(output / 'channel')}):
                    response = judge_shim.OpenAI().chat.completions.create(model='fixture', messages=[])
                return {'candidate_text': response.choices[0].message.content,
                        'response': {'finish_reason': 'stop'}}, ''

            def grader(**kwargs):
                declared_rule_review.run(
                    kwargs['task_id'], task['automated_checks'], '', None, '',
                    task_definition_id=task['task_id'], output_dir=output, grade=rule,
                    judge=review, model='fixture', max_tokens=1024,
                )
                return {'overall_score': 1.0}

            def judge(*args, **kwargs):
                budgets.append(limit_scoring_timeout(10))
                if len(budgets) == 1:
                    clock[0] = 6.0
                    decision = {'context_id': next(iter(discovered['contexts'])), 'status': 'judged',
                                'passed': True, 'reason': '与证据一致', 'evidence_locations': ['sheet A1']}
                    return json.dumps({'decisions': [decision]})
                clock[0] = 10.0
                return '{"decisions":[]}'

            config = {'transport': 'docker-cli', 'harness': 'codex', 'model': 'fixture', 'timeout_seconds': 10}
            with patch.dict('os.environ', {}), patch.object(declared_rule_review, 'profile_for', return_value=profile), \
                    patch('src.utils.scoring_deadline.monotonic', side_effect=lambda: clock[0]), \
                    patch('src.utils.grading.run_grading', side_effect=grader), \
                    patch('src.cli_scoring.docker_judge', side_effect=judge), patch('src.cli_scoring.docker') as docker:
                result = score(source, output, config)

            self.assertEqual(budgets, [10.0, 4.0])
            self.assertEqual(rule_steps, ['discover'])
            self.assertIsNone(result['overall_score'])
            self.assertIn('CLI_SCORING_ROUND_TIMEOUT', result['error'])
            self.assertEqual(json.loads((output / 'result.json').read_text())['config'], config)
            receipt = json.loads((output / 'scoring-timeout.json').read_text())
            self.assertEqual(receipt['stage'], 'rule_review_judge')
            self.assertEqual(receipt['rule_review_batch'], 2)
            self.assertEqual(receipt['rule_review_batches_completed'], 1)
            self.assertEqual(receipt['last_judge_call']['status'], 'timed_out')
            self.assertTrue(json.loads((output / 'control/grade-container.json').read_text())['released'])
            self.assertEqual(docker.call_args.args[:2], ('rm', '-f'))

    def test_pure_rule_score_reports_that_no_desktop_judge_was_called(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'source'
            (source / 'workspace').mkdir(parents=True)
            atomic_json(source / 'task.json', {'task_id': 'rule-only', 'automated_checks': 'fixture', 'grading_type': 'automated'})
            (source / 'transcript.jsonl').write_text('{"role":"assistant","content":"done"}\n')
            atomic_json(source / 'manifest.json', {'schema': 'wildclawbench.cli-scoring-input/v1', 'image': 'frozen', 'files': inventory(source)})
            with patch.dict('os.environ', {}), patch('src.cli_scoring.docker') as docker, patch('src.cli_scoring.desktop_judge') as judge, \
                    patch('src.utils.grading.run_grading', return_value={'overall_score': 1.0}) as grade:
                docker.return_value = '/opt/scoring-runtime/bin/python'
                result = score(source, root / 'result', {'transport': 'agentcube-desktop', 'harness': 'astudio', 'model': 'deepseek', 'timeout_seconds': 60,
                    'rule_image_id':'sha256:'+('a'*64)})
            judge.assert_not_called()
            self.assertEqual(grade.call_args.kwargs['rule_python'], '/opt/scoring-runtime/bin/python')
            self.assertEqual(result['overall_score'], 1)
            data = json.loads((root / 'result/result.json').read_text())
            self.assertEqual(data['scoring']['method'], 'rules')
            self.assertEqual(data['scoring']['rule_execution'], 'docker')
            self.assertEqual(data['scoring']['judge_call_count'], 0)
            created=next(call.args for call in docker.call_args_list if call.args[0]=='create')
            self.assertEqual(created[-2],'sha256:'+('a'*64))
            self.assertEqual(data['scoring']['rule_image_id'],'sha256:'+('a'*64))

    def test_legacy_claude_final_replay_only_marks_existing_frozen_answer(self):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            source = run / 'scoring-input'
            source.mkdir()
            output = run / 'score'
            output.mkdir()
            archive = run / 'claude_code_log'
            archive.mkdir()
            atomic_json(run / 'execution_status.json', {'harness': 'claudecode', 'status': 'finished', 'exit_code': 0})
            rows = [{'type': 'message', 'message': {'role': role, 'content': [{'type': 'text', 'text': value}]}}
                    for role, value in [('user', 'task'), ('assistant', 'verified answer')]]
            original = source / 'transcript.jsonl'
            original.write_text(''.join(json.dumps(row) + '\n' for row in rows))
            saved = original.read_bytes()
            raw = archive / 'chat.json'
            first_result = {'type': 'result', 'subtype': 'success', 'is_error': False,
                            'result': 'earlier answer', 'session_id': 'native-session'}
            for answer, session, error, should_replay in [
                ('different answer', 'native-session', False, False),
                ('verified answer', 'other-session', False, False),
                ('verified answer', 'native-session', True, False),
                ('verified answer', 'native-session', False, True),
            ]:
                native = rows[:1] + [first_result] + rows[1:] + [
                    {**first_result, 'result': answer, 'session_id': session, 'is_error': error}]
                raw.write_text(''.join(json.dumps(row) + '\n' for row in native))
                transcript = scoring_transcript(source, output, rows)
                if not should_replay:
                    self.assertEqual(transcript, original)
                else:
                    self.assertEqual(transcript.parent, output)
                    self.assertTrue(json.loads(transcript.read_text().splitlines()[-1])['message']['end_turn'])
            self.assertEqual(original.read_bytes(), saved)

    def test_desktop_judge_passes_the_real_native_driver_preflight_contract(self):
        from src.e2e.backend import AStudioSandboxDriver
        from src.e2e.agentcube import AgentCubeConfig
        import shutil

        class ProbeDriver(AStudioSandboxDriver):
            def execute(self):
                self.preflight()  # Previously failed on missing definition_inventory.
                assert self.config.create_timeout_seconds <= 60
                self._upload_workspace('fixture', self.batch / 'input/execution')
                self.staging.mkdir(parents=True, exist_ok=True)
                (self.staging / 'native.jsonl').write_text('fixture native trace')
                returned = self.staging / 'returned'
                shutil.copytree(self.batch / 'candidate', returned / 'candidate', symlinks=True)
                shutil.copytree(self.batch / 'input/execution/workspace/evidence', returned / 'evidence')
                (returned / 'candidate/answer.txt').chmod(0o444)
                return {'binding': {'events': [], 'final_response': '{"scores":{"C1":1}}'},
                        'native_path': 'native.jsonl', 'workspace': 'returned'}

        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work / 'candidate').mkdir()
            (work / 'candidate/answer.txt').write_text('original')
            (work / 'candidate/nested').mkdir()
            (work / 'candidate/nested/answer-link').symlink_to('../answer.txt')
            evidence = work / 'full-evidence'
            evidence.mkdir()
            atomic_json(evidence / 'index.json', {'transcript': {'status': 'complete'}})
            atomic_json(work / 'judge-request.json', {'messages': []})
            (work / 'PROMPT.md').write_text('Original scoring instructions')
            with patch('src.e2e.backend.AStudioSandboxDriver', ProbeDriver), \
                    patch.object(AgentCubeConfig, 'load', return_value=AgentCubeConfig(user_id='fixture')), \
                    patch('src.e2e.scoring_workspace.upload') as upload:
                response = desktop_judge(work, {'harness': 'astudio', 'model': 'spark-x2.6', 'template': 'fixture',
                    'timeout_seconds': 60, 'reasoning_effort': 'high'}, None, full_evidence=evidence)
            self.assertTrue(upload.call_args.args[0].capture_complete_workspace)
            self.assertTrue(upload.call_args.args[0].accept_background_title_rollouts)
            self.assertEqual(upload.call_args.args[2], work / 'input/execution/workspace')
            self.assertEqual(json.loads(response)['scores']['C1'], 1)
            self.assertTrue((work / 'judge-native.jsonl').is_file())
            self.assertTrue((work / 'input/execution/workspace/candidate/nested/answer-link').is_symlink())
            self.assertTrue(json.loads((work / 'candidate-integrity.json').read_text())['valid'])
            self.assertTrue(json.loads((work / 'evidence-integrity.json').read_text())['valid'])

    def test_astudio_product_failure_retries_only_after_preservation_and_release(self):
        import shutil
        from types import SimpleNamespace
        from src.e2e.agentcube import AgentCubeConfig
        from src.e2e.backend import AStudioSandboxDriver
        from src.e2e.common import E2EError
        from src.e2e.desktop_scoring import ScoringWorkspace

        for release_confirmed in (True, False):
            with self.subTest(release_confirmed=release_confirmed), tempfile.TemporaryDirectory() as directory:
                work = Path(directory)
                (work / 'candidate').mkdir()
                (work / 'candidate/answer.txt').write_text('original answer')
                atomic_json(work / 'judge-request.json', {'messages': []})
                (work / 'PROMPT.md').write_text('Frozen rubric')
                events, sessions = [], []
                class ProbeDriver(AStudioSandboxDriver):
                    def execute(self):
                        session = f'session-{len(sessions) + 1}'
                        sessions.append(session)
                        events.append(('start', session))
                        def delete(sid):
                            events.append(('release', sid))
                            return {'confirmed': release_confirmed}
                        self.client = SimpleNamespace(delete_session=delete, close=lambda: None)
                        self._phase('COLLECTING', session_id=session, resource_held=True)
                        if len(sessions) == 1:
                            self._phase('COLLECTING', report={'status': 'product_error',
                                        'completion_signal': 'product_state:driver.error'})
                            raise E2EError('CONTROLLER_EXECUTION_INCOMPLETE: product_error')
                        shutil.copytree(self.batch / 'candidate', self.staging / 'returned/candidate')
                        (self.staging / 'native.jsonl').write_text('bound native evidence')
                        return {'binding': {'events': [], 'final_response': '{"scores":{"C1":1}}'},
                                'workspace': 'returned', 'native_path': 'native.jsonl'}

                    def capture_failure_scene(self):
                        events.append(('screen', self.store.get(self.key)['session_id']))

                    def salvage(self, *, include_workspace):
                        assert not include_workspace
                        events.append(('native', self.store.get(self.key)['session_id']))

                def archive(driver, _work):
                    events.append(('archive', driver.store.get(driver.key)['session_id']))
                    return {}

                config = {'harness': 'astudio', 'model': 'fixture', 'template': 'fixture', 'timeout_seconds': 60}
                with patch('src.e2e.backend.AStudioSandboxDriver', ProbeDriver), \
                        patch.object(ScoringWorkspace, 'archive_incomplete_run', archive):
                    if release_confirmed:
                        response = desktop_judge(work, config, AgentCubeConfig(user_id='fixture'))
                        self.assertEqual(json.loads(response)['scores'], {'C1': 1})
                    else:
                        with self.assertRaisesRegex(RuntimeError, 'SANDBOX_RELEASE_UNCONFIRMED'):
                            desktop_judge(work, config, AgentCubeConfig(user_id='fixture'))
                expected = [(step, 'session-1') for step in ('start', 'archive', 'screen', 'native', 'release')]
                if release_confirmed:
                    expected.extend([('start', 'session-2'), ('release', 'session-2')])
                    original = json.loads((work / 'desktop/attempt-state.json').read_text())
                    self.assertFalse(original['resource_held'])
                self.assertEqual(events, expected)
                active = json.loads((work / 'control/state.json').read_text())
                self.assertEqual(active['resource_held'], not release_confirmed)

    def test_desktop_judge_mismatch_preserves_native_evidence_and_does_not_retry(self):
        from types import SimpleNamespace
        from src.e2e.agentcube import AgentCubeConfig
        from src.e2e.backend import AStudioSandboxDriver
        from src.e2e.prompt_transport import PromptVerificationError, verify_astudio_prompt

        events = []

        class ProbeDriver(AStudioSandboxDriver):
            def execute(self):
                events.append('submit')
                self._phase('COLLECTING', session_id='session', resource_held=True, report={'status': 'completed'})
                self.client = SimpleNamespace(delete_session=lambda sid: events.append('release') or {'confirmed': True},
                                              close=lambda: None)
                try:
                    verify_astudio_prompt('Changed rubric', 'Frozen rubric')
                except PromptVerificationError as error:
                    atomic_json(self.staging / 'metadata/prompt-verification.json', error.verification)
                    raise

            def salvage(self):
                events.append('salvage')
                return {'complete': True}

        with tempfile.TemporaryDirectory() as tmp, patch('src.e2e.backend.AStudioSandboxDriver', ProbeDriver):
            work = Path(tmp)
            (work / 'candidate').mkdir()
            atomic_json(work / 'judge-request.json', {'messages': []})
            (work / 'PROMPT.md').write_text('Frozen rubric')
            config = {'harness': 'astudio', 'model': 'fixture', 'template': 'fixture', 'timeout_seconds': 60}
            with self.assertRaisesRegex(PromptVerificationError, 'NATIVE_PROMPT_MISMATCH'):
                desktop_judge(work, config, AgentCubeConfig(user_id='fixture'))
            self.assertEqual(events, ['submit', 'salvage', 'release'])
            receipt = work / 'desktop/staging/metadata/prompt-salvage.json'
            self.assertTrue(json.loads(receipt.read_text())['complete'])

    def test_desktop_candidate_integrity_still_rejects_content_and_file_set_changes(self):
        import shutil
        for mutation in ('edit', 'add', 'delete', 'rename', 'type'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                work = Path(directory)
                (work / 'original/nested').mkdir(parents=True)
                (work / 'original/nested/answer.txt').write_text('original')
                shutil.copytree(work / 'original', work / 'returned')
                file = work / 'returned/nested/answer.txt'
                if mutation == 'edit':
                    file.write_text('modified')  # Same size, different bytes.
                elif mutation == 'add':
                    (work / 'returned/extra.txt').write_text('extra')
                elif mutation == 'rename':
                    file.rename(file.with_name('renamed.txt'))
                else:
                    file.unlink()
                    if mutation == 'type':
                        file.mkdir()
                with self.assertRaisesRegex(RuntimeError, 'CLI_JUDGE_CANDIDATE_DRIFT'):
                    verify_desktop_candidate(work / 'original', work / 'returned', work / 'integrity.json')
                self.assertFalse(json.loads((work / 'integrity.json').read_text())['valid'])

    def test_judge_channel_roundtrips_original_messages_and_response(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def responder():
                for _ in range(50):
                    requests = list(root.glob('*.request.json'))
                    if requests:
                        path = requests[0]
                        data = json.loads(path.read_text())
                        self.assertEqual(data['messages'], [{'role': 'user', 'content': '原 Rubric'}])
                        path.with_name(path.name.replace('.request.', '.response.')).write_text(json.dumps({'text': '{"scores":{"C1":0}}', 'model': 'judge'}))
                        return
                    time.sleep(.02)
                raise AssertionError('request missing')
            thread = threading.Thread(target=responder)
            thread.start()
            with patch.dict('os.environ', {'WCB_JUDGE_CHANNEL': str(root)}):
                response = judge_shim.OpenAI().chat.completions.create(model='judge', messages=[{'role': 'user', 'content': '原 Rubric'}])
            thread.join()
            self.assertEqual(json.loads(response.choices[0].message.content)['scores']['C1'], 0)
            self.assertIsNone(response.usage)

    def test_scoring_rejects_modified_frozen_input_before_docker(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'manifest.json').write_text(json.dumps({'files': [], 'image': 'frozen'}))
            (root / 'task.json').write_text('{}')
            with patch('src.cli_scoring.docker') as docker:
                with self.assertRaisesRegex(RuntimeError, 'INPUT_DRIFT'):
                    score(root, root / 'result', {'transport': 'api'})
                docker.assert_not_called()

    def test_resume_does_not_execute_again_while_independent_score_is_pending(self):
        from eval.run_batch import _load_resume_result
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = root / 'category/case/model-x_20261126_1200'
            (run / 'scoring-input').mkdir(parents=True)
            atomic_json(run / 'scoring-input/manifest.json', {'schema': 'wildclawbench.cli-scoring-input/v1', 'files': [], 'image': 'frozen'})
            atomic_json(run / 'execution_status.json', {'status': 'finished', 'model': 'model-x'})
            task = {'task_id': 'case', 'category': 'category'}
            result = _load_resume_result(root, task, 'model-x', False, False)
            self.assertEqual(result['scoring_status'], 'pending')
            self.assertNotIn('_reliability_rerun', task)


def test_missing_report_pair_resolves_readability_only_when_absence_is_verified(tmp_path, monkeypatch):
    from src.utils import grading
    from src.wildclawbench_grading_core.criterion_states import validate_semantic_response

    criteria = [{"key": "c6_readability", "weight": 1}]
    response = {"scores": {"c6_readability": None}, "criterion_statuses": {
        "c6_readability": {"status": "evidence_insufficient", "reason": "无法核验两版交付"}},
        "claim_reviews": {}}
    monkeypatch.setattr(grading, "_exec_container_grade", lambda *a, **kw: ({"c1_files": 0, "overall_score": 0}, None))
    monkeypatch.setattr(grading, "_grade_llm_rubric",
                        lambda *a, **kw: validate_semantic_response(response, criteria))
    settings = {"task_id": "fixture", "automated_checks": "def grade(): pass", "output_dir": tmp_path,
                "rubric_criteria": criteria, "grading_weights": {"automated": .4, "llm_judge": .6},
                "judge_evidence": {"semantic_status_profile": "evidence-aware-v1"}}

    unconfirmed = grading.run_grading(**settings)
    assert unconfirmed["overall_score"] is None
    assert unconfirmed["_grading"]["unresolved_criteria"] == ["c6_readability"]

    confirmed = grading.run_grading(**settings, missing_report_pair=("results/project_report.docx", "results/project_report.pdf"))
    assert confirmed["overall_score"] == 0
    assert confirmed["_grading"]["criterion_statuses"]["c6_readability"]["status"] == "fail"
