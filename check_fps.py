"""
帧率验证脚本
遍历所有 record.txt 文件，计算每条路线在每种速度/俯仰角配置下的实际帧率，
并与目标 10 fps 比较，输出统计表。
"""
import os
import json
import csv
import re

DATASET_ROOT = r"D:\Malmo\Malmo-0.36.0-Windows-64bit_withBoost_Python3.6\Python_Examples\city_dataset"
OUTPUT_JSON = "fps_validation_result.json"
OUTPUT_CSV = "fps_validation_result.csv"

TARGET_FPS = 10.0

def parse_record_txt(filepath):
    """解析 record.txt，返回时间戳列表（秒）"""
    timestamps = []
    with open(filepath, 'r') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            # 格式: r1_pitch0_1: Time: 0.012 X: 57.00 Y: 7.00 Z: 63.17 Facing: 0.0 Pitch: 0.0 Speed: 4.32
            m = re.search(r'Time:\s*([\d.]+)', line)
            if m:
                try:
                    t = float(m.group(1))
                    timestamps.append(t)
                except ValueError:
                    continue
    return timestamps

def compute_fps_stats(timestamps):
    """根据时间戳列表计算帧率统计"""
    if len(timestamps) < 2:
        return None
    intervals = []
    for i in range(1, len(timestamps)):
        dt = timestamps[i] - timestamps[i - 1]
        if dt > 0:
            intervals.append(dt)
    if not intervals:
        return None
    avg_interval = sum(intervals) / len(intervals)
    avg_fps = 1.0 / avg_interval
    min_fps = 1.0 / max(intervals)
    max_fps = 1.0 / min(intervals)
    total_duration = timestamps[-1] - timestamps[0]
    actual_fps_overall = len(timestamps) / total_duration if total_duration > 0 else 0
    return {
        'frame_count': len(timestamps),
        'total_duration_s': round(total_duration, 3),
        'avg_fps': round(avg_fps, 3),
        'min_fps': round(min_fps, 3),
        'max_fps': round(max_fps, 3),
        'overall_fps': round(actual_fps_overall, 3),
        'error_pct': round((actual_fps_overall - TARGET_FPS) / TARGET_FPS * 100, 2),
    }

def main():
    results = []
    for speed_dir in sorted(os.listdir(DATASET_ROOT)):
        speed_path = os.path.join(DATASET_ROOT, speed_dir)
        if not os.path.isdir(speed_path) or not speed_dir.startswith('speedMode_'):
            continue
        for route_dir in sorted(os.listdir(speed_path)):
            route_path = os.path.join(speed_path, route_dir)
            if not os.path.isdir(route_path) or not route_dir.startswith('route'):
                continue
            for pitch_dir in sorted(os.listdir(route_path)):
                pitch_path = os.path.join(route_path, pitch_dir)
                if not os.path.isdir(pitch_path) or not pitch_dir.startswith('pitch_'):
                    continue
                record_file = os.path.join(pitch_path, 'record.txt')
                if not os.path.exists(record_file):
                    continue
                timestamps = parse_record_txt(record_file)
                stats = compute_fps_stats(timestamps)
                if stats is None:
                    continue
                stats['speed_mode'] = speed_dir
                stats['route'] = route_dir
                stats['pitch'] = pitch_dir
                results.append(stats)
                print(f"{speed_dir}/{route_dir}/{pitch_dir}: "
                      f"{stats['frame_count']} frames, "
                      f"avg_fps={stats['avg_fps']}, "
                      f"error={stats['error_pct']}%")

    # 保存 JSON
    with open(OUTPUT_JSON, 'w') as f:
        json.dump(results, f, indent=2)

    # 保存 CSV
    if results:
        keys = ['speed_mode', 'route', 'pitch', 'frame_count', 'total_duration_s',
                'avg_fps', 'min_fps', 'max_fps', 'overall_fps', 'error_pct']
        with open(OUTPUT_CSV, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(results)

    # 汇总统计
    all_errors = [r['error_pct'] for r in results]
    all_avg_fps = [r['avg_fps'] for r in results]
    print(f"\n=== Summary ===")
    print(f"Total tasks: {len(results)}")
    print(f"Average FPS range: {min(all_avg_fps):.3f} ~ {max(all_avg_fps):.3f}")
    print(f"Error range: {min(all_errors):.2f}% ~ {max(all_errors):.2f}%")
    print(f"Mean error: {sum(all_errors)/len(all_errors):.2f}%")

if __name__ == '__main__':
    main()
