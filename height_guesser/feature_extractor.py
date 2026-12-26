import numpy as np
import os
import warnings

MAX_AUDIO_BYTES = 4 * 1024 * 1024
MAX_AUDIO_SECONDS = 10
ANALYSIS_SAMPLE_RATE = 16000


def load_bounded_audio(audio_path):
    """Analyze only the first ten seconds at a fixed mono sample rate.

    duration bounds decoding before resampling/feature extraction, including
    the audioread fallback needed for browser WebM recordings.
    """
    if os.path.getsize(audio_path) > MAX_AUDIO_BYTES:
        raise ValueError("Audio upload must be 4 MiB or smaller")
    if librosa is None:
        raise RuntimeError("Audio analysis is unavailable")
    try:
        y, sr = librosa.load(audio_path, sr=ANALYSIS_SAMPLE_RATE, mono=True,
                             duration=MAX_AUDIO_SECONDS)
    except Exception as exc:
        raise ValueError("Could not decode this recording. Try a PCM WAV file.") from exc
    if sr != ANALYSIS_SAMPLE_RATE or y.ndim != 1 or len(y) > sr * MAX_AUDIO_SECONDS:
        raise ValueError("Audio decoder exceeded analysis limits")
    if not len(y) or not np.isfinite(y).all():
        raise ValueError("Audio is empty or invalid")
    return y, sr

# Handle librosa import for deployment environments
try:
    import librosa
except ImportError:
    librosa = None
    warnings.warn("Audio analysis unavailable until librosa is installed")


def measure_pitch(y, sr):
    """Measure only voiced frames. Silence must never produce a height."""
    if len(y) < sr // 4 or np.max(np.abs(y)) < 1e-4:
        raise ValueError("Record at least a second of clear speech and try again")
    f0, voiced, _ = librosa.pyin(y, fmin=65, fmax=500, sr=sr)
    pitches = f0[np.isfinite(f0) & (f0 > 0) & voiced]
    if len(pitches) < 4:
        raise ValueError("No steady pitch detected. Try speaking closer to the microphone.")
    return {
        'f0_mean': float(np.mean(pitches)),
        'f0_std': float(np.std(pitches)),
        'f0_min': float(np.min(pitches)),
        'f0_max': float(np.max(pitches)),
        'voiced_fraction': round(len(pitches) / len(f0), 3),
        'duration_seconds': round(len(y) / sr, 2),
    }

def extract_features(audio_path, n_mfcc=13, n_mels=40, *, pitch_only=False):
    """
    Extract audio features from an audio file
    
    Parameters:
    -----------
    audio_path : str
        Path to the audio file
    n_mfcc : int
        Number of MFCC coefficients to extract
    n_mels : int
        Number of Mel bands to generate
        
    Returns:
    --------
    features : dict
        Dictionary containing extracted features
    """
    y, sr = load_bounded_audio(audio_path)
    features = measure_pitch(y, sr)
    if pitch_only:
        return features

    # Extract MFCCs (Mel-frequency cepstral coefficients)
    mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=n_mfcc)
    for i in range(n_mfcc):
        features[f'mfcc{i+1}_mean'] = np.mean(mfccs[i])
        features[f'mfcc{i+1}_std'] = np.std(mfccs[i])
    
    # Mel spectrogram features
    mel_spec = librosa.feature.melspectrogram(y=y, sr=sr, n_mels=n_mels)
    mel_spec_db = librosa.power_to_db(mel_spec, ref=np.max)
    features['mel_mean'] = np.mean(mel_spec_db)
    features['mel_std'] = np.std(mel_spec_db)
    
    # Spectral features
    spectral_centroid = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
    features['spectral_centroid_mean'] = np.mean(spectral_centroid)
    features['spectral_centroid_std'] = np.std(spectral_centroid)
    
    spectral_bandwidth = librosa.feature.spectral_bandwidth(y=y, sr=sr)[0]
    features['spectral_bandwidth_mean'] = np.mean(spectral_bandwidth)
    features['spectral_bandwidth_std'] = np.std(spectral_bandwidth)
    
    spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)[0]
    features['spectral_rolloff_mean'] = np.mean(spectral_rolloff)
    features['spectral_rolloff_std'] = np.std(spectral_rolloff)
    
    # Zero crossing rate
    zcr = librosa.feature.zero_crossing_rate(y)[0]
    features['zcr_mean'] = np.mean(zcr)
    features['zcr_std'] = np.std(zcr)
    
    # Amplitude envelope (RMS energy)
    rms = librosa.feature.rms(y=y)[0]
    features['rms_mean'] = np.mean(rms)
    features['rms_std'] = np.std(rms)
    
    return features

def features_to_vector(features):
    """
    Convert features dictionary to a vector for model input
    """
    # Define the expected features in a specific order
    expected_features = [
        'f0_mean', 'f0_std', 'f0_min', 'f0_max',
        'spectral_centroid_mean', 'spectral_centroid_std',
        'spectral_bandwidth_mean', 'spectral_bandwidth_std',
        'spectral_rolloff_mean', 'spectral_rolloff_std',
        'zcr_mean', 'zcr_std',
        'rms_mean', 'rms_std',
        'mel_mean', 'mel_std'
    ]
    
    # Add MFCC features
    for i in range(13):
        expected_features.append(f'mfcc{i+1}_mean')
        expected_features.append(f'mfcc{i+1}_std')
    
    # Create vector
    vector = np.array([features.get(feature, 0) for feature in expected_features])
    return vector 
