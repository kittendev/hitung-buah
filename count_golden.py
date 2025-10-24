"""
Aplikasi Hitung Apel - Mode Optimal
Wrapper sederhana dengan konfigurasi terbaik untuk akurasi maksimal
"""
import subprocess
import sys
import argparse

def main():
    parser = argparse.ArgumentParser(description='🍎 Aplikasi Hitung Apel - Mode Optimal')
    parser.add_argument('--video', type=str, required=True, help='Path ke file video')
    parser.add_argument('--model', type=str, default='models/apel.pt', help='Path ke model YOLO')
    parser.add_argument('--show', action='store_true', help='Tampilkan video saat proses (default: tidak)')
    parser.add_argument('--tracker', type=str, default='bytetrack_improved', 
                        choices=['bytetrack', 'bytetrack_improved', 'botsort'],
                        help='Tracker yang digunakan (default: bytetrack_improved)')
    
    # Parameter yang bisa disesuaikan
    parser.add_argument('--min-frames', type=int, default=3, 
                        help='Min frame track harus muncul (default: 3, lebih rendah = lebih toleran)')
    parser.add_argument('--min-conf', type=float, default=0.40,
                        help='Min rata-rata confidence (default: 0.40, lebih rendah = lebih toleran)')
    parser.add_argument('--merge-gap', type=int, default=30,
                        help='Max jarak frame untuk gabung (default: 20, lebih rendah = lebih sensitif)')
    parser.add_argument('--merge-dist', type=int, default=120,
                        help='Max jarak pixel untuk gabung (default: 120, lebih rendah = lebih sensitif)')
    parser.add_argument('--no-merge', action='store_true',
                        help='Nonaktifkan penggabungan (hanya filter)')
    
    args = parser.parse_args()
    
    # Konfigurasi optimal
    tracker_file = f"{args.tracker}.yaml"
    
    cmd = [
        sys.executable, 'main.py',
        '--video', args.video,
        '--model', args.model,
        '--tracker', tracker_file,
        '--conf', '0.4',                            # Threshold rendah untuk tangkap lebih banyak
        '--filter-outliers',                        # Hapus track noise
        '--min-track-length', str(args.min_frames),
        '--min-confidence', str(args.min_conf),
    ]
    
    # Tambahkan merge jika tidak dinonaktifkan
    if not args.no_merge:
        cmd.extend([
            '--apply-merge',
            '--merge-gap', str(args.merge_gap),
            '--merge-dist', str(args.merge_dist),
        ])
    
    if not args.show:
        cmd.append('--no-show')
    
    print("="*70)
    print("🍎 APLIKASI HITUNG APEL - MODE OPTIMAL")
    print("="*70)
    print(f"📹 Video: {args.video}")
    print(f"🤖 Model: {args.model}")
    print(f"🔍 Tracker: {args.tracker}")
    print("\n⚙️ Pengaturan saat ini:")
    print("  • Threshold deteksi: 0.4 (sensitif)")
    if not args.no_merge:
        print(f"  • Jarak frame gabung: {args.merge_gap} frame (~{args.merge_gap/30:.1f} detik)")
        print(f"  • Jarak pixel gabung: {args.merge_dist} pixel")
    else:
        print("  • Penggabungan: NONAKTIF")
    print(f"  • Min panjang track: {args.min_frames} frame")
    print(f"  • Min confidence: {args.min_conf}")
    print("  • Filter outlier: AKTIF")
    print("="*70)
    print()
    
    # Jalankan main.py dengan pengaturan optimal
    result = subprocess.run(cmd)
    sys.exit(result.returncode)

if __name__ == '__main__':
    main()
