# EGO VOX

EGO VOX is a Windows desktop audio workstation prototype.

## Status
This repository currently contains a developer preview. It is not yet a finished DAW or production installer. Turkish AI singing, MIDI note editing, recording, advanced mastering and MP3 export are not implemented yet.

## Run from source
1. Install Python 3.11 or newer.
2. Create and activate a virtual environment.
3. Install dependencies with `pip install -r requirements.txt`.
4. Run `python run_ego_vox.py`.

## Build on Windows
Run `build_windows.bat`, or use the GitHub Actions workflow under `.github/workflows/windows-release.yml` to build a Windows installer.

## Current prototype features
- Dark Qt desktop interface
- Import WAV, FLAC, AIFF and OGG audio
- Basic multi-track editing and playback
- Basic gain, pan, compressor, delay, reverb and stereo width controls
- Project save/open
- 24-bit WAV mix export
- NVIDIA GPU detection

The AI singer control is intentionally disabled until a genuine singing voice model is integrated.