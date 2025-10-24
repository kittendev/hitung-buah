
from ultralytics import YOLO
import csv, os, argparse


def main():
	parser = argparse.ArgumentParser(description='Apple counting with YOLO tracking - Optimized')
	parser.add_argument('--video', type=str, help='Path to video file (if not provided, will prompt)')
	parser.add_argument('--model', type=str, default='models/apel.pt', help='Path to YOLO model')
	parser.add_argument('--tracker', type=str, default='bytetrack_improved.yaml', 
	                    choices=['bytetrack.yaml', 'bytetrack_improved.yaml', 'botsort.yaml'],
	                    help='Tracker config to use')
	parser.add_argument('--conf', type=float, default=0.4, help='Confidence threshold (lower catches more)')
	parser.add_argument('--no-show', action='store_true', help='Disable video display')
	
	# Post-processing options
	parser.add_argument('--apply-merge', action='store_true', help='Apply post-processing track merging')
	parser.add_argument('--merge-gap', type=int, default=75, help='Max frame gap for merging')
	parser.add_argument('--merge-dist', type=float, default=175.0, help='Max distance for merging')
	
	# Golden number filters
	parser.add_argument('--min-track-length', type=int, default=5, help='Minimum frames for valid track')
	parser.add_argument('--min-confidence', type=float, default=0.45, help='Minimum avg confidence per track')
	parser.add_argument('--filter-outliers', action='store_true', help='Apply outlier filtering (recommended)')
	
	args = parser.parse_args()

	# Input video path
	video_path = args.video if args.video else input("Masukkan path video: ")
	model = YOLO(args.model)

	os.makedirs('results', exist_ok=True)
	csv_path = os.path.join('results', 'detections.csv')

	print(f"Using tracker: {args.tracker}")
	# Ensure YOLO visual outputs are saved to a single folder and overwritten each run
	# We use results/yolo as the project/name for Ultralyics saving and remove it first
	yolo_project = 'results'
	yolo_name = 'yolo'
	yolo_path = os.path.join(yolo_project, yolo_name)
	if os.path.exists(yolo_path):
		import shutil
		shutil.rmtree(yolo_path)
	os.makedirs(yolo_path, exist_ok=True)

	results = model.track(
		source=video_path,
		tracker=args.tracker,
		show=not args.no_show,
		stream=True,
		conf=args.conf,
		persist=True,
		# Save annotated outputs into results/yolo (overwritten each run)
		project=yolo_project,
		name=yolo_name,
		exist_ok=True,
		save=True,
	)

	rows, apel_ids, frame_idx = [], set(), 0
	for r in results:
		boxes = getattr(r, 'boxes', None)
		if boxes is None:
			frame_idx += 1
			continue
		# assume modern ultralytics API: boxes.xyxy, boxes.cls, boxes.conf, boxes.id
		try:
			xyxy = boxes.xyxy.tolist(); cls_a = boxes.cls.tolist()
			conf_a = boxes.conf.tolist(); ids_a = boxes.id.tolist()
		except Exception:
			frame_idx += 1
			continue
		for (x1, y1, x2, y2), cls_i, conf_i, id_i in zip(xyxy, cls_a, conf_a, ids_a):
			rows.append([frame_idx, int(id_i) if id_i is not None else -1, int(cls_i), float(conf_i), x1, y1, x2, y2])
			if int(cls_i) == 0 and id_i is not None:
				apel_ids.add(int(id_i))
		frame_idx += 1

	with open(csv_path, 'w', newline='') as f:
		w = csv.writer(f)
		w.writerow(['frame', 'id', 'cls', 'conf', 'x1', 'y1', 'x2', 'y2'])
		w.writerows(rows)
	
	# Collect track statistics for filtering
	print(f"\n📁 File hasil: {csv_path}")
	print(f"📹 Total frame diproses: {frame_idx}")
	print(f"🔍 Deteksi Awal: {len(apel_ids)} track ID")
	
	# Apply golden number pipeline
	final_count = len(apel_ids)
	
	if args.filter_outliers or args.apply_merge:
		print("\n" + "="*60)
		print("🔧 Proses Optimasi - Membersihkan hasil...")
		print("="*60)
		
		from merge_tracks import load_tracks, merge_tracks as do_merge, write_merged_csv
		tracks = load_tracks(csv_path, class_filter=0)
		
		# Stage 1: Track quality filtering
		if args.filter_outliers:
			print("\n[Tahap 1] Memfilter deteksi berkualitas rendah...")
			tracks = filter_outlier_tracks(tracks, min_length=args.min_track_length, min_conf=args.min_confidence)
			print(f"  ✓ Track setelah filter: {len(tracks)}")
		
		# Stage 2: Intelligent merging
		if args.apply_merge:
			print("\n[Tahap 2] Menggabungkan track yang terpecah...")
			mapping = do_merge(
				tracks, 
				max_gap=args.merge_gap, 
				max_dist=args.merge_dist, 
				iou_thresh=0.1
			)
			unique_after = set(mapping[tid] for tid in mapping.keys())
			print(f"  ✓ Track setelah penggabungan: {len(unique_after)}")
			
			# Write merged CSV
			merged_path = os.path.join('results', 'detections_merged.csv')
			write_merged_csv(csv_path, merged_path, mapping)
			print(f"  ✓ File hasil gabungan: {merged_path}")
			
			final_count = len(unique_after)
		else:
			final_count = len(tracks)
		
		print("\n" + "="*60)
		print(f"🎯 HASIL AKHIR: {final_count} apel")
		print("="*60)
		
		# Summary
		reduction = len(apel_ids) - final_count
		pct = (reduction / len(apel_ids) * 100) if len(apel_ids) > 0 else 0
		print(f"\nRingkasan:")
		print(f"  Deteksi Awal:      {len(apel_ids)}")
		print(f"  🎯 Hasil Akhir:    {final_count}")
		print(f"  Dihapus:           {reduction} ({pct:.1f}%) - duplikat & noise")
	else:
		print(f"\n🎯 Hasil akhir (tanpa filter): {final_count} apel")
		print("💡 Tip: Gunakan --filter-outliers dan --apply-merge untuk akurasi lebih baik")


def filter_outlier_tracks(tracks, min_length=5, min_conf=0.45):
	"""Simple filter: keep tracks that are long enough and have avg confidence >= min_conf."""
	out = {}
	for tid, dets in tracks.items():
		if len(dets) < min_length:
			continue
		if sum(d['conf'] for d in dets) / len(dets) < min_conf:
			continue
		out[tid] = dets
	return out


if __name__ == "__main__":
	main()
