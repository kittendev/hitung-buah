"""
Merge Tracks - Menggabungkan track yang terpecah
Modul untuk menggabungkan ID track yang sebenarnya adalah objek yang sama
"""

import csv
import argparse
from collections import defaultdict
import math


def iou(b1, b2):
    """Hitung Intersection over Union (IoU) antara 2 bounding box"""
    x1 = max(b1[0], b2[0])
    y1 = max(b1[1], b2[1])
    x2 = min(b1[2], b2[2])
    y2 = min(b1[3], b2[3])
    
    inter_w = max(0, x2 - x1)
    inter_h = max(0, y2 - y1)
    inter = inter_w * inter_h
    
    area1 = max(0, b1[2] - b1[0]) * max(0, b1[3] - b1[1])
    area2 = max(0, b2[2] - b2[0]) * max(0, b2[3] - b2[1])
    union = area1 + area2 - inter
    
    if union == 0:
        return 0.0
    return inter / union


def centroid(b):
    """Hitung titik tengah (centroid) dari bounding box"""
    x1, y1, x2, y2 = b
    return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)


def dist(a, b):
    """Hitung jarak Euclidean antara 2 titik"""
    return math.hypot(a[0] - b[0], a[1] - b[1])


def load_tracks(csv_path, class_filter=None):
    """
    Load deteksi dari CSV dan kelompokkan berdasarkan track ID
    
    Returns:
        tracks[id] = list of {'frame', 'bbox', 'conf', 'cls'}
    """
    tracks = defaultdict(list)
    
    with open(csv_path, newline='') as f:
        r = csv.DictReader(f)
        for row in r:
            try:
                tid = int(row['id'])
            except Exception:
                continue
            
            # Skip ID yang tidak valid
            if tid == -1:
                continue
            
            # Filter berdasarkan class jika diperlukan
            cls = int(row.get('cls', 0))
            if class_filter is not None and cls != class_filter:
                continue
            
            # Parse data
            frame = int(row['frame'])
            x1 = float(row['x1'])
            y1 = float(row['y1'])
            x2 = float(row['x2'])
            y2 = float(row['y2'])
            conf = float(row.get('conf', 0) or 0)
            
            tracks[tid].append({
                'frame': frame,
                'bbox': (x1, y1, x2, y2),
                'conf': conf,
                'cls': cls
            })

    # Urutkan deteksi per track berdasarkan frame
    for tid in list(tracks.keys()):
        tracks[tid].sort(key=lambda x: x['frame'])
    
    return tracks


def summarize_track(dets):
    """Buat ringkasan informasi penting dari track"""
    start = dets[0]['frame']
    end = dets[-1]['frame']
    first_bbox = dets[0]['bbox']
    last_bbox = dets[-1]['bbox']
    avg_conf = sum(d['conf'] for d in dets) / len(dets)
    
    return {
        'start': start,
        'end': end,
        'first_bbox': first_bbox,
        'last_bbox': last_bbox,
        'avg_conf': avg_conf,
        'len': len(dets)
    }


def merge_tracks(tracks, max_gap=30, max_dist=100.0, iou_thresh=0.3):
    """
    Gabungkan track yang kemungkinan adalah objek yang sama
    Menggunakan fungsi cost multi-signal untuk akurasi lebih baik
    
    Args:
        tracks: dict tid -> list deteksi
        max_gap: maksimal jarak frame untuk digabung
        max_dist: maksimal jarak pixel untuk digabung
        iou_thresh: threshold IoU (tidak dipakai di versi ini)
    
    Returns:
        mapping: dict old_tid -> new_tid
    """
    summaries = {tid: summarize_track(dets) for tid, dets in tracks.items()}
    tids = sorted(summaries.keys(), key=lambda t: summaries[t]['start'])
    
    # Union-Find data structure untuk grouping
    parent = {tid: tid for tid in tids}

    def find(a):
        """Cari root parent dari track"""
        while parent[a] != a:
            parent[a] = parent[parent[a]]  # Path compression
            a = parent[a]
        return a

    def union(a, b):
        """Gabungkan 2 track menjadi satu grup"""
        ra = find(a)
        rb = find(b)
        if ra == rb:
            return
        # Pakai ID yang lebih awal sebagai representative
        if summaries[ra]['start'] <= summaries[rb]['start']:
            parent[rb] = ra
        else:
            parent[ra] = rb

    # Proses penggabungan dengan multi-signal cost
    n = len(tids)
    merged_count = 0
    
    for i in range(n):
        a = tids[i]
        s_a = summaries[a]
        
        for j in range(i+1, n):
            b = tids[j]
            s_b = summaries[b]
            
            # Hanya pertimbangkan jika track A selesai sebelum track B mulai
            if s_a['end'] >= s_b['start']:
                continue
            
            # Hitung gap frame
            gap = s_b['start'] - s_a['end']
            if gap > max_gap:
                break  # Tidak perlu cek lebih lanjut (sudah diurutkan)
            
            # === Multi-Signal Merge Cost ===
            
            # 1. Jarak Spasial (posisi)
            ca = centroid(s_a['last_bbox'])
            cb = centroid(s_b['first_bbox'])
            spatial_dist = dist(ca, cb)
            
            # 2. IoU (overlap)
            iou_val = iou(s_a['last_bbox'], s_b['first_bbox'])

            # Conservative IoU gate: jika IoU lebih kecil dari ambang,
            # jangan lanjutkan perhitungan cost (hindari false-merge pada
            # objek yang hanya sedikit atau tidak overlap). Jika iou_thresh
            # <= 0 maka gate dinonaktifkan.
            if iou_thresh > 0 and iou_val < iou_thresh:
                continue
            
            # 3. Konsistensi Ukuran
            size_a = (s_a['last_bbox'][2] - s_a['last_bbox'][0]) * \
                     (s_a['last_bbox'][3] - s_a['last_bbox'][1])
            size_b = (s_b['first_bbox'][2] - s_b['first_bbox'][0]) * \
                     (s_b['first_bbox'][3] - s_b['first_bbox'][1])
            size_ratio = min(size_a, size_b) / max(size_a, size_b) if max(size_a, size_b) > 0 else 0
            
            # === Weighted Cost Function ===
            # Semakin rendah cost = semakin mungkin objek yang sama
            
            temporal_cost = gap / max_gap              # 0-1: gap waktu
            spatial_cost = min(1.0, spatial_dist / max_dist)  # 0-1: jarak posisi
            iou_benefit = max(0, iou_val)              # IoU tinggi = baik
            size_penalty = 1.0 - size_ratio            # ukuran mirip = baik
            
            # Gabungkan dengan bobot
            cost = (0.35 * temporal_cost +      # 35% bobot waktu
                    0.35 * spatial_cost +       # 35% bobot jarak
                    0.15 * size_penalty -       # 15% bobot ukuran
                    0.15 * iou_benefit)         # 15% bonus IoU
            
            # Threshold: cost < 0.5 = kemungkinan objek yang sama
            if cost < 0.5:
                union(a, b)
                merged_count += 1

    # Buat mapping dari old ID ke canonical ID
    mapping = {}
    for tid in tids:
        mapping[tid] = find(tid)

    if merged_count > 0:
        print(f"  Menggabungkan {merged_count} pasang track menggunakan fungsi cost cerdas")
    
    return mapping


def write_merged_csv(in_csv, out_csv, mapping):
    """Tulis hasil merge ke CSV baru dengan ID yang sudah digabung"""
    with open(in_csv, newline='') as fin, open(out_csv, 'w', newline='') as fout:
        r = csv.DictReader(fin)
        writer = csv.writer(fout)
        writer.writerow(['frame', 'id', 'cls', 'conf', 'x1', 'y1', 'x2', 'y2'])
        
        for row in r:
            try:
                tid = int(row['id'])
            except Exception:
                continue
            
            # Gunakan ID baru dari mapping
            new_tid = mapping.get(tid, tid)
            
            writer.writerow([
                row['frame'],
                new_tid,
                row.get('cls', ''),
                row.get('conf', ''),
                row['x1'],
                row['y1'],
                row['x2'],
                row['y2']
            ])


def main():
    parser = argparse.ArgumentParser(description='Gabungkan track ID yang kemungkinan adalah objek yang sama')
    parser.add_argument('--csv', default='results/detections.csv', help='Input CSV deteksi')
    parser.add_argument('--out', default='results/detections_merged.csv', help='Output CSV hasil merge')
    parser.add_argument('--class', dest='class_filter', type=int, default=0, help='Class untuk di-merge (default: 0)')
    parser.add_argument('--max-gap', dest='max_gap', type=int, default=30, help='Max jarak frame untuk merge (default: 30)')
    parser.add_argument('--max-dist', dest='max_dist', type=float, default=100.0, help='Max jarak pixel centroid untuk merge')
    parser.add_argument('--iou', dest='iou_thresh', type=float, default=0.3, help='Threshold IoU untuk merge')
    args = parser.parse_args()

    print('📂 Loading tracks dari', args.csv)
    tracks = load_tracks(args.csv, class_filter=args.class_filter)
    print(f'✅ Ditemukan {len(tracks)} track untuk class {args.class_filter}')

    print('🔄 Memproses penggabungan...')
    mapping = merge_tracks(tracks, max_gap=args.max_gap, max_dist=args.max_dist, iou_thresh=args.iou_thresh)
    
    # Hitung ID unik sebelum dan sesudah
    unique_before = set(tracks.keys())
    unique_after = set(mapping[tid] for tid in mapping.keys())
    
    print(f'📊 Track ID sebelum merge: {len(unique_before)}')
    print(f'📊 Track ID setelah merge: {len(unique_after)}')

    print('💾 Menulis hasil ke', args.out)
    write_merged_csv(args.csv, args.out, mapping)
    print('✅ Selesai!')


if __name__ == '__main__':
    main()
