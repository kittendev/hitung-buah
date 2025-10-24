🟢 README SINGKAT — Hitung Apel Otomatis

Panduan cepat. Ikuti 3 langkah sederhana.

1) Pasang dependensi (sekali saja)

```cmd
python -m pip install -r requirements.txt
```

2) Jalankan program (ganti path video sesuai file Anda)

```cmd
python count_golden.py --video videos/apel/1.mp4
```

Di akhir proses, lihat dua angka di terminal:
- "Deteksi Awal" = berapa kali model melihat objek (sementara)
- "🎯 HASIL AKHIR" = jumlah apel setelah pembersihan (angka yang diinginkan)

Untuk melihat video saat proses:

```cmd
python count_golden.py --video videos/apel/1.mp4 --show
```

3) File hasil
- `results/detections.csv` — semua deteksi mentah (bisa dibuka di Excel)
- `results/detections_merged.csv` — hasil setelah pembersihan (jika diaktifkan)
- `results/yolo` — semua output visual dari YOLO (jika diaktifkan)

Masalah cepat & solusi:
- Hasil terlalu kecil: coba jalankan dengan pengaturan lebih konservatif
	```cmd
	python count_golden.py --video videos/apel/2.mp4 --merge-gap 40 --merge-dist 100
	```
- Hasil terlalu besar: naikkan `--min-frames` atau `--min-conf`
	```cmd
	python count_golden.py --video videos/apel/1.mp4 --min-frames 8 --min-conf 0.50
	```
- Video gelap: turunkan `--min-conf` (mis. 0.35)
	```cmd
	python count_golden.py --video videos/apel/1.mp4 --min-conf 0.35
	```

