"""
voice/audio/devices.py — Enumeration and selection of PortAudio audio devices.

All the functions import `sounddevice` lazily: the module can be
imported without sounddevice installed; the ImportError is raised
only when the call is actually made.

Typical use:
    from voice.audio.devices import list_devices, get_default_input

    devices = list_devices()
    for d in devices:
        print(d["index"], d["name"], d["channels_in"], d["channels_out"])

    default_mic = get_default_input()
"""
from __future__ import annotations

from typing import Optional


def _import_sd():
    """Import sounddevice lazily, with an explicit message if it is missing."""
    try:
        import sounddevice as sd  # noqa: PLC0415
        return sd
    except ImportError as exc:
        raise ImportError(
            "sounddevice not found. "
            "Install the voice dependencies: pip install '.[voice]'"
        ) from exc


def list_devices() -> list[dict]:
    """
    Return the list of all the audio devices available through PortAudio.

    Returns:
        List of dicts with the keys:
            - index (int)          : PortAudio index of the device
            - name (str)           : device name
            - channels_in (int)    : number of input channels (0 if output only)
            - channels_out (int)   : number of output channels (0 if input only)
            - default_samplerate (float): default sample rate of the device
            - hostapi (int)        : host API index (ALSA, CoreAudio, WASAPI, etc.)

    Raises:
        ImportError: if sounddevice is not installed.
    """
    sd = _import_sd()
    raw = sd.query_devices()
    # query_devices() returns a DeviceList (list-like of dicts)
    result: list[dict] = []
    for idx, dev in enumerate(raw):
        result.append(
            {
                "index": idx,
                "name": dev.get("name", ""),
                "channels_in": dev.get("max_input_channels", 0),
                "channels_out": dev.get("max_output_channels", 0),
                "default_samplerate": dev.get("default_samplerate", 0.0),
                "hostapi": dev.get("hostapi", -1),
            }
        )
    return result


def get_default_input() -> Optional[int]:
    """
    Return the index of the default input device (microphone).

    Returns:
        Integer index of the default device, or None if unavailable.

    Raises:
        ImportError: if sounddevice is not installed.
    """
    sd = _import_sd()
    try:
        dev = sd.query_devices(kind="input")
        # The index is found by querying the whole list and looking for the match
        all_devices = sd.query_devices()
        for idx, d in enumerate(all_devices):
            if d.get("name") == dev.get("name") and d.get("hostapi") == dev.get("hostapi"):
                return idx
    except Exception:  # noqa: BLE001
        pass
    return None


def get_default_output() -> Optional[int]:
    """
    Return the index of the default output device (speaker/headphones).

    Returns:
        Integer index of the default device, or None if unavailable.

    Raises:
        ImportError: if sounddevice is not installed.
    """
    sd = _import_sd()
    try:
        dev = sd.query_devices(kind="output")
        all_devices = sd.query_devices()
        for idx, d in enumerate(all_devices):
            if d.get("name") == dev.get("name") and d.get("hostapi") == dev.get("hostapi"):
                return idx
    except Exception:  # noqa: BLE001
        pass
    return None
