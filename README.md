# EGO VOX — Developer Preview 0.1.0

Windows 11 için yerel çalışan masaüstü müzik düzenleme uygulamasının ilk geliştirme sürümü.

## Bu sürümde gerçekten çalışanlar
- Koyu temalı PySide6 masaüstü arayüzü (Windows/macOS/Linux Python ortamında)
- WAV/FLAC/AIFF/OGG içe aktarma
- Çoklu ses kanalı listesi ve temel waveform görünümü
- Seçili ses parçasını oynatma/durdurma
- Ses parçasını saniye noktasından bölme ve silme
- Proje kaydetme/açma (`.egovox`, yanında `.assets` klasörü)
- Basit gain, pan, compressor, delay, reverb ve stereo-width işlemleri
- Stereo WAV 24-bit mix dışa aktarma
- Açılışta NVIDIA `nvidia-smi` ile GPU/VRAM sorgulama

## Henüz bulunmayanlar
- Gerçek AI kadın şarkıcı / Türkçe şarkı sentezi
- MIDI içe aktarma ve nota editörü
- Gerçek zamanlı ses kaydı
- Otomasyon, gelişmiş EQ ve profesyonel mastering
- MP3 dışa aktarma
- Windows installer/EXE bu kaynak arşivinde derlenmiş değildir.

AI vokal butonu bilerek üretim yapmaz. Türkçe fonemleri kapsayan, lisansı ve model kartı doğrulanmış bir DiffSinger uyumlu model/voicebank bulunmadan konuşma sentezini şarkı gibi göstermemek için güvenli biçimde durur.

## Geliştirme ortamında çalıştırma
Python 3.11 veya 3.12 önerilir.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
$env:PYTHONPATH = "src"
python run_ego_vox.py
```

## Windows EXE oluşturma
```powershell
.venv\Scripts\Activate.ps1
$env:PYTHONPATH = "src"
pyinstaller --noconfirm --clean --windowed --name "EGO VOX" --collect-all PySide6 --collect-all soundfile run_ego_vox.py
```
Çıktı `dist\EGO VOX\` altında oluşur. Inno Setup ile kurulum paketi üretmek için `installer.iss` dosyası kullanılabilir.

## Mimari notu
- UI: PySide6 / Qt 6
- Audio arrays: NumPy float32
- Audio I/O: SoundFile/libsndfile
- Project: JSON manifest + ayrı WAV asset klasörü
- AI singer: henüz bağlanmadı; sonraki aşamada ayrı süreç/adapter üzerinden DiffSinger uyumlu inference motoru ve Türkçe phonemizer/voicebank bağlanacak.

## Model lisansı ve doğrulama
Bu pakete üçüncü taraf ses modeli veya ses bankası dahil edilmemiştir. Model ve voicebank lisansı, ticari kullanım izni, eğitim verisi/izin durumu ve Türkçe fonem kapsamı doğrulanmadan dağıtıma eklenmeyecektir.
