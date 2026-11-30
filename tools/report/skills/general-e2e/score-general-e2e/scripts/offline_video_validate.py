#!/usr/bin/env python3
"""Offline codec smoke tests with synthetic pixels, never candidate evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


def run(argv):
    return subprocess.run(argv, check=True, capture_output=True, timeout=30).stdout


def probe(output, ffmpeg=None, ffprobe=None):
    ffmpeg = ffmpeg or shutil.which('ffmpeg')
    ffprobe = ffprobe or shutil.which('ffprobe')
    if not ffmpeg or not ffprobe:
        raise RuntimeError('SCORING_VIDEO_RUNTIME_UNAVAILABLE: ffmpeg and ffprobe are required')
    output = Path(output); output.mkdir(parents=True, exist_ok=True)
    results = []
    for encoder, codec in [('libx264', 'h264'), ('mpeg4', 'mpeg4')]:
        source = output / (codec + '.mp4')
        run([ffmpeg, '-v', 'error', '-y', '-threads', '1', '-filter_threads', '1', '-f', 'lavfi', '-i', 'color=c=red:s=32x24:r=2',
             '-frames:v', '2', '-an', '-c:v', encoder, '-threads', '1', '-pix_fmt', 'yuv420p', str(source)])
        metadata = json.loads(run([ffprobe, '-v', 'error', '-select_streams', 'v:0',
            '-show_entries', 'stream=codec_name,width,height', '-of', 'json', str(source)]))['streams'][0]
        pixels = run([ffmpeg, '-v', 'error', '-threads', '1', '-filter_threads', '1', '-i', str(source), '-frames:v', '1', '-threads', '1',
                      '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'])
        if metadata != {'codec_name': codec, 'width': 32, 'height': 24} or len(pixels) != 32 * 24 * 3:
            raise RuntimeError('SCORING_VIDEO_RUNTIME_UNAVAILABLE: invalid decoded frame')
        if not all(pixels[i] >= 220 and pixels[i+1] <= 30 and pixels[i+2] <= 30 for i in range(0,len(pixels),3)):
            raise RuntimeError('SCORING_VIDEO_RUNTIME_UNAVAILABLE: decoded pixels mismatch')
        results.append({'codec': codec, 'width': 32, 'height': 24,
                        'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                        'decoded_frame_sha256': hashlib.sha256(pixels).hexdigest(), 'pixels_verified': True})
    result = {'schema_version':'wildclawbench.video-runtime-probe/v1','status':'PASS',
              'ffmpeg':str(ffmpeg),'ffprobe':str(ffprobe),'codecs':results,'network_used':False}
    (output/'observations.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path)
    parser.add_argument('--ffmpeg');parser.add_argument('--ffprobe')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='scorer-video-probe-') as temporary:
        print(json.dumps(probe(args.output_dir or Path(temporary),args.ffmpeg,args.ffprobe)))
