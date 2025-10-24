# 📁 Struktur Code - Penjelasan Sederhana

## File Utama (Yang Perlu Dipahami)

### 1️⃣ **count_golden.py** ⭐ (PALING PENTING)
**Fungsi**: Wrapper sederhana dengan setting optimal untuk user
**Cara pakai**: 
```
python count_golden.py --video videos/apel/1.mp4
```

**Isi code**:
- Terima input parameter dari user (video, model, tracker, dll)
- Set parameter optimal otomatis
- Panggil `main.py` dengan parameter yang sudah dioptimalkan
- Tampilkan info setting yang dipakai

**Kenapa ada file ini?**: 
Biar user tidak perlu ingat semua parameter teknis. Cukup jalankan ini!

---

### 2️⃣ **main.py** (Core Engine)
**Fungsi**: Melakukan deteksi + tracking + filtering + merging

**Alur kerja**:
1. Load model YOLO
2. Jalankan tracking pada video (frame by frame)
3. Simpan hasil ke CSV
4. Filter track berkualitas rendah (noise)
5. Gabungkan track yang terpecah (merge)
6. Tampilkan hasil akhir

**Fungsi penting**:
- `main()`: Orchestrator utama
- `filter_outlier_tracks()`: Buang deteksi noise/palsu

**Output**: 
- File CSV: `results/detections.csv`
- Hasil akhir: Jumlah apel yang akurat

---

### 3️⃣ **merge_tracks.py** (Track Merger)
**Fungsi**: Menggabungkan ID yang sebenarnya objek yang sama

**Kenapa perlu?**: 
Kadang 1 apel terdeteksi dengan 2 ID berbeda karena:
- Apel ketutupan sebentar (occlusion)
- Tracker kehilangan jejak sebentar
- Apel keluar-masuk frame

**Algoritma**:
1. Hitung jarak waktu (gap frame)
2. Hitung jarak spasial (posisi)
3. Hitung similarity ukuran
4. Hitung IoU (overlap)
5. Gabungkan dengan weighted cost function

**Fungsi penting**:
- `merge_tracks()`: Logika utama penggabungan
- `load_tracks()`: Load data dari CSV
- `write_merged_csv()`: Simpan hasil

---

### 4️⃣ **evaluator.py** (Validator - Opsional)
**Fungsi**: Bandingkan hasil dengan ground truth (data benar)

**Kapan dipakai?**: 
Saat ingin validasi akurasi dengan data yang sudah dilabeli manual

**Metrik yang dihitung**:
- **Precision**: Berapa % deteksi yang benar
- **Recall**: Berapa % objek nyata yang terdeteksi
- **F1-Score**: Rata-rata harmonis precision & recall
- **MAE**: Mean Absolute Error untuk counting
- **MAPE**: Mean Absolute Percentage Error

**Cara pakai**:
```
python evaluator.py --gt ground_truth.csv --pred results/detections.csv
```

---

## Struktur Data

### CSV Format (results/detections.csv)
```
frame,id,cls,conf,x1,y1,x2,y2
0,1,0,0.85,100,200,150,250
1,1,0,0.87,105,205,155,255
1,2,0,0.76,300,100,350,150
```

**Penjelasan kolom**:
- `frame`: Nomor frame video (0, 1, 2, ...)
- `id`: Track ID (1, 2, 3, ...) - ID unik per objek
- `cls`: Class (0 = apel)
- `conf`: Confidence (0.0-1.0) - tingkat keyakinan AI
- `x1,y1,x2,y2`: Koordinat bounding box

---

## Alur Pipeline (Flow Lengkap)

```
1. USER menjalankan:
   python count_golden.py --video input.mp4

2. count_golden.py memanggil:
   python main.py --video input.mp4 --conf 0.4 --apply-merge --filter-outliers ...

3. main.py:
   ├─ Load YOLO model
   ├─ Track frame by frame
   ├─ Simpan ke CSV (detections.csv)
   └─ Panggil filter + merge

4. filter_outlier_tracks():
   ├─ Buang track < 3 frame (terlalu pendek)
   ├─ Buang track confidence rendah
   ├─ Buang track dengan gerakan aneh
   └─ Return: track yang valid

5. merge_tracks():
   ├─ Load track dari CSV
   ├─ Hitung cost antar track
   ├─ Gabungkan track yang mirip
   └─ Return: mapping ID lama → ID baru

6. Output:
   🎯 HASIL AKHIR: 19 apel
```

---

## Parameter Penting (Yang Bisa Dituning)

### Detection
- `--conf`: Threshold confidence (default: 0.4)
  - Lebih rendah = deteksi lebih sensitif
  - Lebih tinggi = lebih ketat

### Filtering
- `--min-frames`: Min frame track harus muncul (default: 3)
- `--min-confidence`: Min avg confidence (default: 0.40)

### Merging
- `--merge-gap`: Max jarak frame (default: 50)
  - Lebih kecil = lebih konservatif
  - Lebih besar = lebih agresif
- `--merge-dist`: Max jarak pixel (default: 120)
  - Lebih kecil = lebih konservatif
  - Lebih besar = lebih agresif

---

## Tips Membaca Code

### Untuk Pemula:
1. Mulai dari `count_golden.py` (paling sederhana)
2. Lihat bagaimana parameter di-pass ke `main.py`
3. Baca docstring (""" komentar di awal fungsi """)
4. Fokus ke `main()` function di masing-masing file

### Untuk Advanced:
1. Pelajari `merge_tracks.py` - algoritma cost function
2. Pahami Union-Find di fungsi `merge_tracks()`
3. Lihat Hungarian algorithm di `evaluator.py`
4. Eksperimen tuning bobot di cost function

---

## Troubleshooting Code

### Error: "No module named 'ultralytics'"
**Solusi**: Install dependencies
```
pip install -r requirements.txt
```

### Error: "FileNotFoundError: models/apel4.pt"
**Solusi**: Pastikan file model ada di folder `models/`

### Hasil tidak akurat
**Solusi**: Tuning parameter (lihat README.md)

### Code lambat
**Solusi**: 
- Gunakan `--no-show` (jangan tampilkan video)
- Pakai tracker `bytetrack` (lebih cepat)

---

## Modifikasi Code (Untuk Developer)

### Mengubah Algoritma Merge
Edit di `merge_tracks.py`, fungsi `merge_tracks()`:
```python
# Ubah bobot cost function
cost = (0.35 * temporal_cost +      # <-- ubah bobot
        0.35 * spatial_cost +       # <-- ubah bobot
        0.15 * size_penalty -       # <-- ubah bobot
        0.15 * iou_benefit)         # <-- ubah bobot
```

### Menambah Filter Baru
Edit di `main.py`, fungsi `filter_outlier_tracks()`:
```python
# Tambahkan filter baru, contoh:
# Filter berdasarkan aspect ratio
for tid, dets in tracks.items():
    # ... filter lainnya ...
    
    # Filter baru
    for d in dets:
        w = d['bbox'][2] - d['bbox'][0]
        h = d['bbox'][3] - d['bbox'][1]
        aspect_ratio = w / h
        if aspect_ratio < 0.5 or aspect_ratio > 2.0:
            stats['aspect'] += 1
            continue
    
    filtered[tid] = dets
```

### Menambah Metrik Evaluasi
Edit di `evaluator.py`, fungsi `evaluate()`:
```python
# Tambah metrik baru
accuracy = total_tp / (total_tp + total_fp + total_fn)
print(f'Accuracy: {accuracy:.4f}')
```

---

## Dependencies Utama

```
ultralytics    # YOLO11 framework
opencv-python  # Video processing
numpy          # Numerical operations
scipy          # Hungarian algorithm (evaluator)
```

---

**Dibuat dengan ❤️ untuk memudahkan pemahaman code**
