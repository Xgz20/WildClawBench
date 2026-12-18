import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from src.execution_evidence import (
    cli_execution_instructions, freeze_prompt, render_cli_execution_prompt, verify_frozen_prompt, verify_prompt_bytes,
)
from src.wildclawbench_workspace import render_execution_prompt, PROMPT_PROFILE


class ExecutionPromptEvidenceTests(unittest.TestCase):
    def fixture(self):
        task = {'prompt': '原样引用 `/tmp_workspace`；只用 bash。\r\n{"path":"/tmp_workspace/x"}\n不要联网。'}
        rendered, adaptation = render_execution_prompt(task['prompt'], 'linux')
        instructions = 'Existing execution instructions.\n'
        payload = (instructions+rendered).encode()
        metadata = {'base_prompt_sha256': hashlib.sha256(task['prompt'].encode()).hexdigest(),
                    'effective_prompt_sha256': hashlib.sha256(payload).hexdigest(),
                    'execution_instructions_sha256': hashlib.sha256(instructions.encode()).hexdigest(),
                    'adaptation': adaptation}
        rows = [{'message': {'role': 'user', 'content': [{'type': 'text', 'text': payload.decode()}]}}]
        return task, payload, metadata, rows

    def test_windows_linux_context_keeps_literal_commands_and_payload_bytes(self):
        task, _, _, _ = self.fixture()
        task['prompt'] += '\r\n保留 PowerShell 示例及路径 input/销售 数据.csv。'
        for platform in ['linux','windows']:
            rendered, metadata = render_execution_prompt(task['prompt'], platform)
            context = rendered[:metadata['body_char_offset']]
            self.assertNotIn('PowerShell', context)
            self.assertEqual(metadata['context_sha256'], hashlib.sha256(context.encode()).hexdigest())
            self.assertEqual(metadata['effective_prompt_sha256'], hashlib.sha256(rendered.encode()).hexdigest())
            self.assertEqual(rendered[metadata['body_char_offset']:].encode(), task['prompt'].encode())
            self.assertEqual(metadata['profile'], PROMPT_PROFILE)
            self.assertFalse(metadata['body_rewritten'])
            self.assertNotIn('命令是示例', rendered)
            self.assertNotIn('优先采用', rendered)

    def test_actual_user_prompt_must_be_bound_and_assistant_echo_is_not_enough(self):
        task, payload, metadata, rows = self.fixture()
        self.assertTrue(verify_prompt_bytes(payload, metadata, task, rows)['actual_user_prompt_verified'])
        for damaged in [[], [{'role':'assistant','content':payload.decode()}], [{'role':'user','content':task['prompt']}]]:
            with self.subTest(rows=damaged), self.assertRaisesRegex(ValueError, 'UNBOUND'):
                verify_prompt_bytes(payload, metadata, task, damaged)

    def test_freeze_retains_bytes_and_missing_pairs_fail_closed(self):
        task, payload, metadata, rows = self.fixture()
        with tempfile.TemporaryDirectory() as temporary:
            output=Path(temporary)/'out';output.mkdir();source=Path(temporary)/'source';source.mkdir()
            self.assertIsNone(freeze_prompt(output,source,task,rows))
            self.assertIsNone(verify_frozen_prompt(source,task,rows))
            (output/'effective-prompt.md').write_bytes(payload)
            with self.assertRaisesRegex(ValueError,'MISSING'):freeze_prompt(output,source,task,rows)
            (output/'prompt.json').write_text(json.dumps(metadata))
            proof=freeze_prompt(output,source,task,rows)
            self.assertEqual(proof,verify_frozen_prompt(source,task,rows))
            self.assertEqual((source/'execution-prompt.md').read_bytes(),payload)

    def test_adaptation_claim_cannot_hide_rewritten_body_or_context_drift(self):
        task,payload,metadata,rows=self.fixture()
        for key,value in [('body_rewritten',True),('context_sha256','0'*64),('effective_prompt_sha256','0'*64)]:
            altered=copy.deepcopy(metadata);altered['adaptation'][key]=value
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'ADAPTATION_INVALID'):
                verify_prompt_bytes(payload,altered,task,rows)

    def test_frozen_public_context_is_sent_verbatim_and_hash_checked(self):
        task, _, metadata, _ = self.fixture()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            context = '公开日期口径\r\n'.encode()
            (root / 'exec').mkdir()
            public = root / 'exec/AGENTS.md'
            public.write_bytes(context)
            task |= {'workspace_path': str(root), 'cli_public_context_sha256': hashlib.sha256(context).hexdigest()}
            prefix = cli_execution_instructions(task)
            rendered, _ = render_execution_prompt(task['prompt'], 'linux')
            payload = (prefix + rendered).encode()
            metadata['execution_instructions_sha256'] = hashlib.sha256(prefix.encode()).hexdigest()
            metadata['effective_prompt_sha256'] = hashlib.sha256(payload).hexdigest()
            self.assertIn(context, payload)
            rows = [{'role': 'user', 'content': payload.decode()}]
            self.assertTrue(verify_prompt_bytes(payload, metadata, task, rows)['actual_user_prompt_verified'])
            altered = {**task, 'cli_public_context_sha256': '0' * 64}
            with self.assertRaisesRegex(ValueError, 'PUBLIC_CONTEXT_DRIFT'):
                verify_prompt_bytes(payload, metadata, altered, rows)
            public.unlink()
            public.symlink_to('../private')
            with self.assertRaisesRegex(ValueError, 'NOT_REGULAR_FILE'):
                cli_execution_instructions(task)

    def test_workflow_medium_prefix_is_bound_only_for_wf50_claudecode(self):
        task = {'task_id': 'wf50_example', 'prompt': '题目正文。\r\n保留换行。',
                'dataset_selection': {'series_id': 'wf50'}}
        plain, plain_metadata = render_cli_execution_prompt(task, workspace='/tmp_workspace')
        prefix = '请使用动态工作流模式完成以下任务。工作流规模采用medium。\n\n'
        effective, metadata = render_cli_execution_prompt(task, workspace='/tmp_workspace', claudecode=True)
        self.assertEqual(effective, prefix + plain)
        self.assertEqual(metadata['adaptation'], plain_metadata['adaptation'])
        rows = [{'role': 'user', 'content': effective}]
        self.assertEqual(verify_prompt_bytes(effective.encode(), metadata, task, rows)['workflow_prompt_profile'],
                         'wf50-claudecode-workflow-medium/v1')
        with self.assertRaisesRegex(ValueError, 'UNBOUND'):
            verify_prompt_bytes(effective.encode(), metadata, task, [{'role': 'user', 'content': plain}])
        other_dataset = {**task, 'dataset_selection': {'series_id': 'different-dataset'}}
        other_path = {**task, 'dataset_selection': None, 'file_path': '/repo/tasks/general/other/case.md'}
        for other in (other_dataset, other_path):
            self.assertEqual(render_cli_execution_prompt(other, workspace='/tmp_workspace', claudecode=True),
                             (plain, plain_metadata))
        current_task = {**other_path, 'file_path': '/repo/tasks/workflow/wf50/operations/case.md'}
        self.assertEqual(render_cli_execution_prompt(current_task, workspace='/tmp_workspace', claudecode=True),
                         (effective, metadata))


if __name__ == '__main__':unittest.main()
