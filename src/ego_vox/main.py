from __future__ import annotations
import json, sys, shutil, subprocess, platform
from pathlib import Path
import numpy as np
import soundfile as sf
from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QAction, QPainter, QColor, QPen, QFont
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFileDialog, QListWidget, QListWidgetItem, QSplitter, QFrame,
    QSlider, QComboBox, QLineEdit, QTextEdit, QMessageBox, QProgressBar, QDoubleSpinBox,
    QInputDialog)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from .audio import load_audio, save_audio, mix_tracks

APP = "EGO VOX"
DARK = """
QWidget { background:#101116; color:#E9E8F0; font-family:'Segoe UI'; font-size:10pt; }
QMainWindow { background:#101116; }
QFrame#panel { background:#191A22; border:1px solid #292A35; border-radius:10px; }
QLabel#muted { color:#9293A2; }
QLabel#brand { color:#D4B7FF; font-size:22pt; font-weight:700; letter-spacing:2px; }
QPushButton { background:#292633; border:1px solid #393448; border-radius:7px; padding:8px 13px; }
QPushButton:hover { background:#39324A; border-color:#9271C6; }
QPushButton#primary { background:#8C5BD6; color:white; border:0; font-weight:700; }
QPushButton#primary:hover { background:#A274E8; }
QPushButton:disabled { color:#666; background:#222; }
QListWidget, QTextEdit, QLineEdit, QComboBox { background:#12131A; border:1px solid #30313D; border-radius:6px; padding:7px; }
QSlider::groove:horizontal { height:5px; background:#343340; border-radius:2px; }
QSlider::handle:horizontal { background:#B68AF1; width:13px; margin:-5px 0; border-radius:6px; }
QProgressBar { border:0; background:#292936; border-radius:3px; height:6px; }
QProgressBar::chunk { background:#A779E8; border-radius:3px; }
"""

class Waveform(QWidget):
    def __init__(self):
        super().__init__(); self.audio=None; self.setMinimumHeight(110)
    def set_audio(self, audio): self.audio=audio; self.update()
    def paintEvent(self, event):
        p=QPainter(self); p.fillRect(self.rect(), QColor('#12131A'))
        p.setPen(QPen(QColor('#292A38'),1))
        for x in range(0,self.width(),80): p.drawLine(x,0,x,self.height())
        p.setPen(QPen(QColor('#B58AF0'),1.2))
        cy=self.height()/2; p.drawLine(0,int(cy),self.width(),int(cy))
        if self.audio is not None and len(self.audio):
            a=self.audio.mean(axis=1) if self.audio.ndim>1 else self.audio
            bins=max(1,self.width()); step=max(1,len(a)//bins)
            for x in range(bins):
                seg=a[x*step:min(len(a),(x+1)*step)]
                if len(seg):
                    amp=float(np.max(np.abs(seg))); h=amp*(self.height()*.43)
                    p.drawLine(x,int(cy-h),x,int(cy+h))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle('EGO VOX'); self.resize(1440,900)
        self.tracks=[]; self.project_path=None; self.current_index=-1; self.sr=44100
        self.player=QMediaPlayer(self); self.output=QAudioOutput(self); self.player.setAudioOutput(self.output)
        self.player.errorOccurred.connect(lambda *_: self.statusBar().showMessage('Oynatma hatası: ses biçimi veya aygıt kontrol edilmeli',6000))
        self._build(); self._hardware_check()

    def _panel(self):
        f=QFrame(); f.setObjectName('panel'); return f
    def _build(self):
        root=QWidget(); self.setCentralWidget(root); outer=QVBoxLayout(root); outer.setContentsMargins(16,14,16,12); outer.setSpacing(12)
        top=QHBoxLayout(); brand=QLabel('EGO VOX'); brand.setObjectName('brand'); top.addWidget(brand)
        sub=QLabel('AI VOCAL STUDIO  /  LOCAL WORKSTATION'); sub.setObjectName('muted'); top.addWidget(sub); top.addStretch()
        for label,fn in [('Yeni Proje',self.new_project),('Aç',self.open_project),('Kaydet',self.save_project),('WAV Dışa Aktar',self.export_mix)]:
            b=QPushButton(label); b.clicked.connect(fn); top.addWidget(b)
        outer.addLayout(top)
        split=QSplitter(Qt.Horizontal); outer.addWidget(split,1)
        # left: singer
        left=self._panel(); left.setMinimumWidth(310); ll=QVBoxLayout(left); ll.setContentsMargins(14,14,14,14)
        title=QLabel('EGO SINGER'); title.setStyleSheet('font-size:14pt;font-weight:700;color:#D4B7FF'); ll.addWidget(title)
        ll.addWidget(QLabel('Türkçe sözler')); self.lyrics=QTextEdit(); self.lyrics.setPlaceholderText('Şarkı sözlerini buraya yaz...'); self.lyrics.setPlainText('sarf ettiğin sözler\nkalbime saplanır bir bıçak gibi\n kendimden korkuyorum ben\nbırakırsam ben de kendimi'); self.lyrics.setMinimumHeight(145); ll.addWidget(self.lyrics)
        row=QHBoxLayout(); row.addWidget(QLabel('Vokal')); self.voice=QComboBox(); self.voice.addItems(['Kadın • sinematik (model bekleniyor)','Ses bankası seçilmedi']); row.addWidget(self.voice); ll.addLayout(row)
        row=QHBoxLayout(); row.addWidget(QLabel('Tempo')); self.bpm=QDoubleSpinBox(); self.bpm.setRange(40,240); self.bpm.setValue(90); self.bpm.setSuffix(' BPM'); row.addWidget(self.bpm); ll.addLayout(row)
        row=QHBoxLayout(); row.addWidget(QLabel('Ton')); self.key=QComboBox(); self.key.addItems(['A minör','C minör','D minör','E minör','F minör','G minör','C majör','D majör']); row.addWidget(self.key); ll.addLayout(row)
        self._slider(ll,'Duygusallık',0,100,78); self._slider(ll,'Nefes yoğunluğu',0,100,42); self._slider(ll,'Vibrato',0,100,35); self._slider(ll,'Ses inceliği',-12,12,2)
        self.generate=QPushButton('◈  VOKAL ÜRET'); self.generate.setObjectName('primary'); self.generate.clicked.connect(self.singer_unavailable); ll.addWidget(self.generate)
        note=QLabel('Şarkı sentezi: Türkçe uyumlu ses bankası henüz doğrulanmadı. Bu buton sahte vokal üretmez.'); note.setWordWrap(True); note.setObjectName('muted'); ll.addWidget(note); ll.addStretch()
        split.addWidget(left)
        # center: timeline
        center=self._panel(); cl=QVBoxLayout(center); cl.setContentsMargins(14,14,14,14)
        head=QHBoxLayout(); h=QLabel('PROJE ZAMAN ÇİZELGESİ'); h.setStyleSheet('font-size:13pt;font-weight:700'); head.addWidget(h); head.addStretch()
        for label,fn in [('Ses içe aktar',self.import_audio),('Ses kaydet',self.record_notice),('Parça ekle',self.add_empty_track)]:
            b=QPushButton(label); b.clicked.connect(fn); head.addWidget(b)
        cl.addLayout(head)
        controls=QHBoxLayout()
        for label,fn in [('▶ Oynat',self.play_selected),('Ⅱ Duraklat',self.player.pause),('■ Durdur',self.player.stop),('✂ Kes',self.split_selected),('Sil',self.remove_selected)]:
            b=QPushButton(label); b.clicked.connect(fn); controls.addWidget(b)
        controls.addStretch(); cl.addLayout(controls)
        self.track_list=QListWidget(); self.track_list.currentRowChanged.connect(self.select_track); self.track_list.setMinimumHeight(200); cl.addWidget(self.track_list,1)
        self.wave=Waveform(); cl.addWidget(self.wave)
        self.track_info=QLabel('Parça seçilmedi'); self.track_info.setObjectName('muted'); cl.addWidget(self.track_info)
        # mixer
        right=self._panel(); right.setMinimumWidth(250); rl=QVBoxLayout(right); rl.setContentsMargins(14,14,14,14)
        rh=QLabel('EGO MIX'); rh.setStyleSheet('font-size:14pt;font-weight:700;color:#D4B7FF'); rl.addWidget(rh)
        self.mix_sliders={}
        self._slider(right,'Gain',-12,12,0,'gain_db'); self._slider(right,'Pan',-100,100,0,'pan'); self._slider(right,'Compressor',0,100,0,'comp'); self._slider(right,'Reverb',0,100,18,'reverb_mix'); self._slider(right,'Delay',0,100,0,'delay_mix'); self._slider(right,'Stereo genişliği',0,200,100,'width')
        rl.addWidget(QLabel('Delay zamanı (ms)')); self.delay_time=QDoubleSpinBox(); self.delay_time.setRange(1,1200); self.delay_time.setValue(320); rl.addWidget(self.delay_time)
        apply=QPushButton('Seçili parçaya uygula'); apply.clicked.connect(self.apply_mix_settings); rl.addWidget(apply)
        rl.addStretch(); split.addWidget(center); split.addWidget(right); split.setSizes([340,760,280])
        self.statusBar().showMessage('Hazır • Yerel proje');
        self._make_menu()

    def _slider(self,parent,label,lo,hi,val,key=None):
        box=QVBoxLayout(); row=QHBoxLayout(); lab=QLabel(label); val_lab=QLabel(str(val)); val_lab.setObjectName('muted'); row.addWidget(lab); row.addStretch(); row.addWidget(val_lab); box.addLayout(row)
        s=QSlider(Qt.Horizontal); s.setRange(lo,hi); s.setValue(val); box.addWidget(s); parent.addLayout(box) if isinstance(parent,QVBoxLayout) else parent.layout().addLayout(box)
        if key: self.mix_sliders[key]=(s,val_lab)
        s.valueChanged.connect(lambda v,l=val_lab:l.setText(str(v)))
        return s
    def _make_menu(self):
        m=self.menuBar().addMenu('Dosya')
        for name,fn in [('Yeni',self.new_project),('Aç',self.open_project),('Kaydet',self.save_project),('WAV dışa aktar',self.export_mix),('Çıkış',self.close)]:
            a=QAction(name,self); a.triggered.connect(fn); m.addAction(a)
    def _hardware_check(self):
        gpu='GPU bilgisi alınamadı (NVIDIA sürücüsü/CUDA kontrol edilecek)'
        try:
            r=subprocess.run(['nvidia-smi','--query-gpu=name,memory.total,memory.free','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=3)
            if r.returncode==0 and r.stdout.strip():
                parts=r.stdout.strip().split(','); gpu=f'{parts[0].strip()} • VRAM {parts[1].strip()} MB toplam / {parts[2].strip()} MB boş'
        except Exception: pass
        self.statusBar().showMessage(f'Windows/işletim sistemi: {platform.system()} • {gpu}',12000)
    def singer_unavailable(self):
        QMessageBox.information(self,'EGO SINGER — model doğrulaması bekleniyor','Bu sürümde gerçek Türkçe şarkı söyleme modeli bağlı değil. Konuşma senteziyle taklit üretmek yerine üretim durduruldu. Türkçe fonem kapsamı ve lisansı doğrulanmış DiffSinger uyumlu ses bankası bulunduğunda bu arayüz gerçek sentez motoruna bağlanacak.')
    def record_notice(self):
        QMessageBox.information(self,'Ses kaydı','Ses kayıt altyapısı bir sonraki geliştirme aşamasında eklenecek. Bu sürümde kayıt özelliği henüz etkin değil.')
    def new_project(self):
        if self.tracks and QMessageBox.question(self,'Yeni proje','Mevcut proje temizlensin mi?')!=QMessageBox.Yes: return
        self.tracks=[]; self.project_path=None; self.refresh_tracks(); self.lyrics.clear(); self.statusBar().showMessage('Yeni proje')
    def import_audio(self):
        paths,_=QFileDialog.getOpenFileNames(self,'Ses dosyası içe aktar','','Ses (*.wav *.flac *.aiff *.ogg)')
        for path in paths:
            try:
                data,sr=load_audio(path)
                if self.tracks and sr!=self.sr:
                    QMessageBox.warning(self,'Örnekleme hızı',f'{sr} Hz dosya, proje {self.sr} Hz. Bu sürüm otomatik resample yapmıyor.'); continue
                if not self.tracks: self.sr=sr
                self.tracks.append({'name':Path(path).stem,'source':path,'audio':data,'sr':sr,'offset':0,'gain_db':0,'pan':0,'comp':0,'reverb_mix':0,'delay_mix':0,'delay_ms':320,'width':1.0})
            except Exception as e: QMessageBox.critical(self,'İçe aktarma hatası',str(e))
        self.refresh_tracks()
    def add_empty_track(self):
        self.tracks.append({'name':f'Audio {len(self.tracks)+1}','audio':None,'offset':0,'gain_db':0,'pan':0,'comp':0,'reverb_mix':0,'delay_mix':0,'delay_ms':320,'width':1.0}); self.refresh_tracks()
    def refresh_tracks(self):
        self.track_list.clear()
        for i,t in enumerate(self.tracks):
            item=QListWidgetItem(f'{i+1:02d}   {t["name"]}'+('   • AUDIO' if t.get('audio') is not None else '   • BOŞ')); self.track_list.addItem(item)
        if self.tracks: self.track_list.setCurrentRow(0)
        else: self.wave.set_audio(None); self.track_info.setText('Parça seçilmedi')
    def select_track(self,row):
        self.current_index=row
        if 0<=row<len(self.tracks):
            t=self.tracks[row]; self.wave.set_audio(t.get('audio')); self.track_info.setText(f'{t["name"]}  |  {t.get("sr",self.sr)} Hz  |  {len(t["audio"])/t.get("sr",self.sr):.2f} sn' if t.get('audio') is not None else 'Boş ses kanalı')
    def selected(self): return self.tracks[self.current_index] if 0<=self.current_index<len(self.tracks) else None
    def play_selected(self):
        t=self.selected()
        if not t or t.get('audio') is None: return
        import tempfile
        fd,path=tempfile.mkstemp(suffix='.wav'); import os; os.close(fd)
        save_audio(path,t['audio'],t['sr']); self.player.setSource(QUrl.fromLocalFile(path)); self.player.play()
    def remove_selected(self):
        if self.current_index<0:return
        self.tracks.pop(self.current_index); self.refresh_tracks()
    def split_selected(self):
        t=self.selected()
        if not t or t.get('audio') is None:return
        sec,ok=QInputDialog.getDouble(self,'Parçayı böl','Bölme noktası (saniye):',len(t['audio'])/t['sr']/2,0.01,len(t['audio'])/t['sr']-.01,2)
        if not ok:return
        n=int(sec*t['sr']); a=t['audio']; first=dict(t); second=dict(t); first['audio']=a[:n].copy(); second['audio']=a[n:].copy(); second['name']=t['name']+' (2)'; second['offset']=t.get('offset',0)+n
        self.tracks[self.current_index:self.current_index+1]=[first,second]; self.refresh_tracks()
    def apply_mix_settings(self):
        t=self.selected()
        if not t:return
        for k,(s,_) in self.mix_sliders.items():
            v=s.value(); t[k]=v/100 if k in ('comp','reverb_mix','delay_mix') else (v/100 if k=='width' else v/100 if k=='pan' else v)
        t['delay_ms']=self.delay_time.value(); self.statusBar().showMessage('Mixer ayarları seçili parçaya uygulandı',4000)
    def export_mix(self):
        if not self.tracks: QMessageBox.information(self,'Dışa aktar','Önce ses dosyası içe aktar.'); return
        path,_=QFileDialog.getSaveFileName(self,'Mix WAV olarak dışa aktar','ego_vox_mix.wav','WAV (*.wav)')
        if not path:return
        try: save_audio(path,mix_tracks(self.tracks,self.sr),self.sr); self.statusBar().showMessage(f'WAV oluşturuldu: {path}',8000)
        except Exception as e: QMessageBox.critical(self,'Dışa aktarma hatası',str(e))
    def save_project(self):
        path=self.project_path
        if not path: path,_=QFileDialog.getSaveFileName(self,'Projeyi kaydet','ego_project.egovox','EGO VOX Projesi (*.egovox)')
        if not path:return
        folder=Path(path+'.assets'); folder.mkdir(parents=True,exist_ok=True); items=[]
        for i,t in enumerate(self.tracks):
            item={k:v for k,v in t.items() if k!='audio'}
            if t.get('audio') is not None:
                asset=folder/f'track_{i}.wav'; save_audio(str(asset),t['audio'],t['sr']); item['asset']=str(asset)
            items.append(item)
        doc={'version':1,'sample_rate':self.sr,'bpm':self.bpm.value(),'key':self.key.currentText(),'lyrics':self.lyrics.toPlainText(),'tracks':items}
        Path(path).write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding='utf-8'); self.project_path=path; self.statusBar().showMessage('Proje kaydedildi',4000)
    def open_project(self):
        path,_=QFileDialog.getOpenFileName(self,'EGO VOX projesi aç','','EGO VOX (*.egovox)')
        if not path:return
        try:
            doc=json.loads(Path(path).read_text(encoding='utf-8')); self.sr=doc.get('sample_rate',44100); self.bpm.setValue(doc.get('bpm',90)); self.lyrics.setPlainText(doc.get('lyrics',''))
            self.tracks=[]
            for t in doc.get('tracks',[]):
                t['audio']=load_audio(t['asset'])[0] if t.get('asset') and Path(t['asset']).exists() else None; self.tracks.append(t)
            self.project_path=path; self.refresh_tracks()
        except Exception as e: QMessageBox.critical(self,'Proje açılamadı',str(e))


def main():
    app=QApplication(sys.argv); app.setStyleSheet(DARK); w=MainWindow(); w.show(); sys.exit(app.exec())
if __name__=='__main__': main()
