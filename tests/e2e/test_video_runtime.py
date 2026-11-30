from pathlib import Path
import importlib.util
import json
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from src.e2e import headless_worker as worker

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('video_probe',ROOT/'tools/report/skills/general-e2e/score-general-e2e/scripts/offline_video_validate.py')
video=importlib.util.module_from_spec(spec);spec.loader.exec_module(video)


class VideoRuntimeTests(unittest.TestCase):
    def test_missing_codec_binary_is_not_accepted_as_browser_support(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(video.shutil,'which',return_value=None):
            with self.assertRaisesRegex(RuntimeError,'VIDEO_RUNTIME_UNAVAILABLE'):video.probe(Path(directory))

    def test_synthetic_probe_verifies_pixels_not_only_reported_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            def run(args):
                if 'ffprobe' in args[0]:return b'{"streams":[{"codec_name":"h264","width":32,"height":24}]}'
                return b'bad pixels' if 'rawvideo' in args else b''
            with patch.object(video,'run',side_effect=run),self.assertRaisesRegex(RuntimeError,'decoded frame'):
                video.probe(Path(directory),'/test/ffmpeg','/test/ffprobe')

    def test_video_check_happens_before_judge_and_does_not_decode_candidate(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);attempt=root/'attempt';candidate=attempt/'candidate-original';candidate.mkdir(parents=True)
            movie=candidate/'recording.mp4';movie.write_bytes(b'possibly corrupt candidate input')
            (attempt/'private').mkdir();(attempt/'private/task.md').write_text('## Prompt\n读取 recording.mp4\n\n## Expected Behavior\n验证视频')
            skill=root/'skill';(skill/'scripts').mkdir(parents=True);(skill/'scripts/offline_video_validate.py').write_text('frozen probe')
            with patch.object(worker.subprocess,'run',return_value=subprocess.CompletedProcess([],1,'','codec unavailable')) as run:
                with self.assertRaisesRegex(RuntimeError,'VIDEO_RUNTIME_UNAVAILABLE'):
                    worker.prepare_video_environment(attempt,skill,python=Path('/managed/python'))
                self.assertNotIn(str(movie),run.call_args.args[0])
            self.assertEqual(movie.read_bytes(),b'possibly corrupt candidate input')
            with patch.object(worker.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'{"status":"PASS"}','')):
                worker.prepare_video_environment(attempt,skill,python=Path('/managed/python'))

    def test_nonvideo_attempt_does_not_require_new_runtime(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(worker.subprocess,'run') as run:
            worker.prepare_video_environment(Path(directory),Path('/old/frozen/skill'),python=Path('/managed/python'))
            run.assert_not_called()

    def test_extra_candidate_video_cannot_force_an_environment_error(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(worker.subprocess,'run') as run:
            attempt=Path(directory);(attempt/'candidate-original').mkdir();(attempt/'private').mkdir()
            (attempt/'candidate-original/fake.mp4').write_bytes(b'candidate-controlled')
            (attempt/'private/task.md').write_text('## Prompt\n只交付文本。\n\n## Additional Notes\n可以另做mp4扩展集')
            worker.prepare_video_environment(attempt,Path('/old/frozen/skill'),python=Path('/managed/python'))
            run.assert_not_called()


if __name__=='__main__':unittest.main()
