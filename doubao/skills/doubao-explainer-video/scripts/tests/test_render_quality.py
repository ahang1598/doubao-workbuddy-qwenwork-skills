import json
from pathlib import Path
import sys,tempfile,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from render_quality import read_profile,check_quality
from backend_catalog import BACKENDS
from init_backend import initialize
from release_fixtures import make_release

class QualityTests(unittest.TestCase):
    def test_default_rejects_low_resolution_and_accepts_hd_or_portrait(self):
        with self.assertRaisesRegex(ValueError,'FINAL_RESOLUTION_TOO_LOW'):
            check_quality({'width':640,'height':360})
        for w,h in [(1920,1080),(1080,1920),(1080,1080),(3840,2160)]:
            self.assertTrue(check_quality({'width':w,'height':h})['resolutionReady'])

    def test_preview_and_custom_are_explicit(self):
        v={'width':640,'height':360}
        self.assertFalse(check_quality(v,{'mode':'preview'})['resolutionReady'])
        with self.assertRaisesRegex(ValueError,'CUSTOM_RESOLUTION_REASON_REQUIRED'):
            check_quality(v,{'mode':'custom'})
        self.assertTrue(check_quality(v,{'mode':'custom','reason':'User requests 640x360'})['resolutionReady'])

    def test_all_six_initialize_hd_and_keep_preview_lightweight(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);skill=root/'skill';make_release(skill)
            for backend in BACKENDS:
                for mode in ['final','preview']:
                    with self.subTest(backend=backend,mode=mode):
                        project=root/(backend+'-'+mode)
                        result=initialize(skill,backend,project,profile=mode)
                        p=project/('video-plan.json' if backend=='remotion' else 'video-config.json')
                        v=json.loads(p.read_text());v=v['video'] if backend=='remotion' else v
                        self.assertEqual((v['width'],v['height']),(1920,1080) if mode=='final' else (640,360))
                        self.assertEqual(read_profile(project)['mode'],mode)
                        self.assertFalse(result['rendered'])
                        self.assertFalse((project/'node_modules').exists())

if __name__=='__main__':unittest.main()
