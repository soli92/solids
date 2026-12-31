"""The far-end reference delivered to the AEC advances with the playback.

No audio hardware: synthetic clip (ramp) and simulated capture callbacks
of 30 ms at 16 kHz, called directly.
"""
from __future__ import annotations

import numpy as np

from voice.audio.capture import AudioCapture
from voice.audio.playback import PlaybackFarEndSink

FRAME = 480  # 30 ms @ 16 kHz


class _Recorder:
    """Fake AEC: records (mic, ref) and returns the mic."""

    def __init__(self) -> None:
        self.calls: list = []

    def process(self, mic, ref=None):
        self.calls.append((mic.copy(), None if ref is None else np.array(ref)))
        return mic


def _capture(sink, aec, n_callbacks, length=FRAME):
    cap = AudioCapture(config=None, aec_processor=aec, far_end_sink=sink)
    for _ in range(n_callbacks):
        cap._audio_callback(np.zeros((length, 1), dtype="float32"), length, None, None)


def test_the_reference_advances_one_frame_per_callback():
    clip = np.arange(FRAME * 5, dtype="float32")  # ramp: 5 frames
    sink = PlaybackFarEndSink()
    sink.push(clip)
    aec = _Recorder()
    _capture(sink, aec, 5)
    for k, (mic, ref) in enumerate(aec.calls):
        assert ref is not None and len(ref) == len(mic) == FRAME
        np.testing.assert_array_equal(ref, clip[k * FRAME:(k + 1) * FRAME])


def test_when_the_clip_ends_the_reference_is_silence():
    clip = np.ones(FRAME + FRAME // 2, dtype="float32")
    sink = PlaybackFarEndSink()
    sink.push(clip)
    aec = _Recorder()
    _capture(sink, aec, 3)
    r1, r2 = aec.calls[1][1], aec.calls[2][1]
    np.testing.assert_array_equal(r1[: FRAME // 2], 1.0)
    np.testing.assert_array_equal(r1[FRAME // 2:], 0.0)
    np.testing.assert_array_equal(r2, np.zeros(FRAME, dtype="float32"))


def test_mic_shorter_than_the_frame_gets_a_reference_of_the_same_length():
    clip = np.arange(1000, dtype="float32")
    sink = PlaybackFarEndSink()
    sink.push(clip)
    aec = _Recorder()
    _capture(sink, aec, 3, length=100)
    for k, (mic, ref) in enumerate(aec.calls):
        assert len(ref) == len(mic) == 100
        np.testing.assert_array_equal(ref, clip[k * 100:(k + 1) * 100])


def test_queued_clips_are_read_in_sequence():
    sink = PlaybackFarEndSink()
    sink.push(np.full(FRAME, 1.0, dtype="float32"))
    sink.push(np.full(FRAME, 2.0, dtype="float32"))
    np.testing.assert_array_equal(sink.read(FRAME), 1.0)
    np.testing.assert_array_equal(sink.read(FRAME), 2.0)


def test_without_sink_the_reference_stays_none():
    aec = _Recorder()
    _capture(None, aec, 2)
    assert all(ref is None for _, ref in aec.calls)


# --- TSK-1281: 22.050 Hz TTS clip resampled to the capture rate ----------------------

TTS_RATE = 22050
CAPTURE_RATE = 16000


def _sine(freq, duration_s, rate):
    t = np.arange(int(round(duration_s * rate))) / rate
    return np.sin(2 * np.pi * freq * t).astype("float32")


def test_22050_clip_is_queued_at_16k_and_the_frame_covers_30_ms_of_the_clip():
    clip = _sine(440.0, 1.0, TTS_RATE)  # 1 s of synthetic TTS
    sink = PlaybackFarEndSink()
    assert sink.samplerate == CAPTURE_RATE
    sink.push(clip, samplerate=TTS_RATE)
    aec = _Recorder()
    n = CAPTURE_RATE // FRAME  # 33 full 30 ms frames in 1 s
    _capture(sink, aec, n + 1)
    expected = _sine(440.0, 1.0, CAPTURE_RATE)  # same signal sampled at 16 kHz
    for k in range(n):
        ref = aec.calls[k][1]
        # frame k is the clip between k*30 ms and (k+1)*30 ms, not 480 samples at 22.050 Hz (21.8 ms)
        np.testing.assert_allclose(ref, expected[k * FRAME:(k + 1) * FRAME], atol=0.02)
    # 1 s of clip = 16,000 samples: the last frame has 16000 - 33*480 = 160, then silence
    tail = aec.calls[n][1]
    assert np.count_nonzero(tail[160:]) == 0 and np.count_nonzero(tail[:160]) > 0


def test_without_resampling_the_reference_runs_ahead():
    # Negative check: the 22.050 Hz clip queued as it is ends up in 22050/480 = 46 frames
    # instead of 33, and at frame 20 it is already at 0.6 s instead of 0.6 s * 16/22.05.
    clip = _sine(440.0, 1.0, TTS_RATE)
    sink = PlaybackFarEndSink()
    sink.push(clip)  # without samplerate: assumed to be at the capture rate already
    aec = _Recorder()
    _capture(sink, aec, 20)
    expected = _sine(440.0, 1.0, CAPTURE_RATE)
    k = 19
    assert np.max(np.abs(aec.calls[k][1] - expected[k * FRAME:(k + 1) * FRAME])) > 0.5


def test_same_rate_no_resampling():
    from voice.audio.playback import resample_linear
    clip = np.arange(FRAME * 2, dtype="float32")
    np.testing.assert_array_equal(resample_linear(clip, CAPTURE_RATE, CAPTURE_RATE), clip)
    sink = PlaybackFarEndSink()
    sink.push(clip, samplerate=CAPTURE_RATE)
    np.testing.assert_array_equal(sink.read(FRAME * 2), clip)


def test_play_passes_the_clip_rate_to_the_sink(monkeypatch):
    import sys
    import types
    from voice.audio.playback import AudioPlayback

    fake = types.SimpleNamespace(
        play=lambda *a, **k: None,
        get_stream=lambda: types.SimpleNamespace(active=False),
        stop=lambda: None,
    )
    monkeypatch.setitem(sys.modules, "sounddevice", fake)
    cfg = types.SimpleNamespace(audio=types.SimpleNamespace(output_device=None),
                                aec=types.SimpleNamespace(enabled=True))
    pb = AudioPlayback(cfg)
    # 0.5 s at 16 kHz = 8,000 queued samples, not 11,025
    sink2 = PlaybackFarEndSink()
    pb.set_far_end_sink(sink2)
    pb.play(_sine(440.0, 0.5, TTS_RATE), samplerate=TTS_RATE)
    read_frames = sink2.read(12000)
    assert np.count_nonzero(read_frames[8000:]) == 0 and np.count_nonzero(read_frames[7900:8000]) > 0
