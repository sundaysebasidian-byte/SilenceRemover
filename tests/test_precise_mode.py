"""Exercise /upload with off-keyframe silence boundaries and actual FFmpeg."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app


class PreciseModeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        folders = {}
        for name in ('UPLOAD_FOLDER', 'TEMP_FOLDER', 'OUTPUT_FOLDER'):
            path = self.root / name
            path.mkdir()
            folders[name] = str(path)
        folder_patch = patch.multiple(app, **folders)
        folder_patch.start()
        self.addCleanup(folder_patch.stop)
        self.source = self.root / 'sample.mp4'
        # Three flat luma levels, with only the middle one silent. Keep a
        # single GOP so neither silence boundary can be stream-copied exactly.
        subprocess.run([
            'ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
            "nullsrc=s=32x32:r=25:d=3,geq=lum='if(lt(N,20),40,if(lt(N,55),160,215))':cb=128:cr=128",
            '-f', 'lavfi', '-i',
            "aevalsrc='if(between(t,0.8,2.2),0,0.5*cos(2*PI*440*t))':s=48000:d=3",
            '-c:v', 'mpeg4', '-g', '250', '-sc_threshold', '1000000000',
            '-c:a', 'alac', str(self.source)
        ], check=True)

    def upload(self, **fields):
        with self.source.open('rb') as video:
            res = app.app.test_client().post('/upload', data={
                'video': (video, self.source.name), 'padding': '0', **fields
            })
        self.assertEqual(res.status_code, 200, res.json)
        self.assertEqual(res.json['silences_found'], 1)
        output = Path(app.OUTPUT_FOLDER) / res.json['filename']
        streams = json.loads(subprocess.check_output([
            'ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name',
            '-of', 'json', str(output)
        ]))['streams']
        return output, [stream['codec_name'] for stream in streams]

    def test_precise_mode_keeps_only_the_two_sounding_sections(self):
        output, codecs = self.upload(precise='true')
        # One average grayscale sample per frame. Check both retained ranges
        # and their actual join, not just the displayed duration.
        levels = subprocess.check_output([
            'ffmpeg', '-v', 'error', '-i', str(output), '-vf', 'scale=1:1',
            '-pix_fmt', 'gray', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'
        ])
        dark = sum(value < 65 for value in levels)
        bright = sum(value > 195 for value in levels)
        self.assertTrue(19 <= dark <= 21 and 19 <= bright <= 21, list(levels))
        self.assertEqual(len(levels), dark + bright, list(levels))
        self.assertTrue(all(value < 65 for value in levels[:dark]), list(levels))
        self.assertEqual(codecs, ['h264', 'aac'])
        self.assertAlmostEqual(app.get_video_duration(output), 1.6, delta=0.06)

    def test_omitting_precise_mode_still_stream_copies(self):
        _, codecs = self.upload()
        self.assertEqual(codecs, ['mpeg4', 'alac'])
