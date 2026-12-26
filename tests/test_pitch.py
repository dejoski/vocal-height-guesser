"""Offline voice checks, no microphones or network calls."""
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
import numpy as np

from height_guesser import feature_extractor as fx
from height_guesser.height_predictor import HeightPredictor


class PitchTests(unittest.TestCase):
    def test_uses_only_finite_voiced_frames(self):
        f0 = np.array([120, 120, np.nan, 500, 119, 121])
        voiced = np.array([True, True, True, False, True, True])
        decoder = SimpleNamespace(pyin=Mock(return_value=(f0, voiced, None)))
        with patch.object(fx, 'librosa', decoder):
            result = fx.measure_pitch(np.ones(16000), 16000)
        self.assertEqual(result['f0_mean'], 120)
        self.assertEqual(result['voiced_fraction'], 0.667)
        self.assertEqual(result['duration_seconds'], 1)

    def test_silence_and_unvoiced_input_are_not_guessed(self):
        with self.assertRaises(ValueError):
            fx.measure_pitch(np.zeros(16000), 16000)
        decoder = SimpleNamespace(pyin=Mock(return_value=(np.ones(12), np.zeros(12, bool), None)))
        with patch.object(fx, 'librosa', decoder), self.assertRaises(ValueError):
            fx.measure_pitch(np.ones(16000), 16000)

    def test_missing_decoder_never_invents_pitch(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(fx, 'librosa', None):
            path = Path(folder) / 'voice.wav'
            path.write_bytes(b'fixture')
            with self.assertRaises(RuntimeError):
                fx.extract_features(path)

    def test_nearest_tenth_converts_to_next_foot(self):
        self.assertEqual(HeightPredictor.cm_to_imperial(182.87), (6, 0, 72))
        for value in (0, -1, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                HeightPredictor().predict({'f0_mean': value})

    def test_upload_and_all_exit_paths(self):
        try:
            import flask
        except ImportError:
            self.skipTest('Deploy test requires Flask')
        from height_guesser.app import app
        with tempfile.TemporaryDirectory() as folder, patch.dict(app.config, UPLOAD_FOLDER=folder):
            client = app.test_client()
            for data, status in [
                (ValueError('Invalid recording'), 400),
                (RuntimeError('missing package'), 503),
                (OSError('internal detail'), 500),
                ({'f0_mean': 120.0, 'voiced_fraction': .6, 'duration_seconds': 1.0}, 200),
            ]:
                with patch('height_guesser.app.extract_features', side_effect=[data]):
                    response = client.post('/predict', data={'audio': (io.BytesIO(b'fixture'), 'test.wav')})
                self.assertEqual(response.status_code, status)
                self.assertEqual(list(Path(folder).iterdir()), [])
                if status == 200:
                    self.assertIsNone(response.json['confidence'])
                    self.assertEqual(response.json['pitch_hz'], 120.0)
            with patch('werkzeug.datastructures.FileStorage.save', side_effect=OSError('no space')):
                response = client.post('/predict', data={'audio': (io.BytesIO(b'fixture'), 'test.wav')})
                self.assertEqual(response.status_code, 500)
                self.assertNotIn(b'no space', response.data)
