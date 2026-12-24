"""Initialization preserves task requirements independently of silent demos."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
from backend_catalog import BACKENDS
from init_backend import initialize, main
from release_fixtures import make_release


class InitDeliveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='init-delivery-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.skill = self.root / 'skill'
        make_release(self.skill)

    def test_each_backend_starts_with_explanation_contract(self):
        for backend in BACKENDS:
            with self.subTest(backend=backend):
                project = self.root / backend
                result = initialize(self.skill, backend, project)
                contract = json.loads((project / 'delivery-requirements.json').read_text())
                self.assertEqual(contract, {
                    'schemaVersion': 1, 'purpose': 'explanation',
                    'audio': 'narration', 'captions': True,
                })
                self.assertEqual(result['deliveryRequirements'], contract)
                self.assertFalse(result['deliveryReady'])
                self.assertFalse(result['rendered'])

    def test_showcase_requires_music_without_loading_voice(self):
        project = self.root / 'showcase'
        result = initialize(self.skill, 'three', project, purpose='showcase')
        self.assertEqual(result['deliveryRequirements'], {
            'schemaVersion': 1, 'purpose': 'showcase', 'audio': 'music', 'captions': False,
        })
        self.assertFalse((project / 'assets/voice-profiles').exists())

    def test_preview_keeps_the_same_audio_caption_requirement(self):
        result = initialize(self.skill, 'remotion', self.root / 'preview', profile='preview')
        self.assertEqual(result['deliveryRequirements']['audio'], 'narration')
        self.assertTrue(result['deliveryRequirements']['captions'])
        self.assertFalse(result['deliveryReady'])

    def test_user_sound_and_caption_exceptions_are_recorded(self):
        for suffix, options, audio, captions in (
            ('silent', {'audio_mode': 'silent'}, 'silent', False),
            ('music', {'audio_mode': 'music'}, 'music', False),
            ('no-captions', {'captions': False}, 'narration', False),
        ):
            with self.subTest(exception=suffix):
                result = initialize(self.skill, 'svg-canvas', self.root / suffix,
                                    delivery_reason='User explicitly requested this exception', **options)
                contract = result['deliveryRequirements']
                self.assertEqual(contract['audio'], audio)
                self.assertIs(contract['captions'], captions)
                self.assertIn('User explicitly', contract['reason'])

    def test_unexplained_exception_fails_before_output_is_created(self):
        for index, options in enumerate(({'audio_mode': 'silent'}, {'captions': False},
                                         {'purpose': 'showcase', 'audio_mode': 'narration'})):
            output = self.root / f'rejected-{index}'
            with self.subTest(options=options), self.assertRaises(ValueError):
                initialize(self.skill, 'three', output, **options)
            self.assertFalse(output.exists())

    def test_cli_passes_explicit_task_requirements(self):
        out = io.StringIO()
        with patch('init_backend.initialize', return_value={'status': 'initialized'}) as init, redirect_stdout(out):
            code = main(['--backend', 'three', '--output', str(self.root / 'cli'),
                         '--purpose', 'showcase', '--audio-mode', 'silent', '--no-captions',
                         '--delivery-reason', 'User asked for silence'])
        self.assertEqual(code, 0)
        self.assertEqual(init.call_args.kwargs['purpose'], 'showcase')
        self.assertEqual(init.call_args.kwargs['audio_mode'], 'silent')
        self.assertIs(init.call_args.kwargs['captions'], False)
        self.assertEqual(init.call_args.kwargs['delivery_reason'], 'User asked for silence')


if __name__ == '__main__':
    unittest.main()
