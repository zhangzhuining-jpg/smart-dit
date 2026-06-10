#!/usr/bin/env python3
"""
示例：对视频文件进行 AI 语义搜索

用法：
    python examples/search_video.py /path/to/video.mp4
    python examples/search_video.py /path/to/video.mp4 "a person smiling"
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.metadata import VideoFile
from src.frames import extract_video_frames
from src.search import CLIPSearchEngine


def main():
    if len(sys.argv) < 2:
        print("用法: python search_video.py <视频路径> [搜索词]")
        print("示例: python search_video.py ./my_video.mov \"a person wearing red\"")
        sys.exit(1)

    video_path = sys.argv[1]
    query = sys.argv[2] if len(sys.argv) > 2 else "person, outdoor scene"

    # 1. 提取元数据
    print(f"\n{'='*50}")
    print(f"视频: {Path(video_path).name}")
    print(f"{'='*50}")

    video = VideoFile(video_path)
    m = video.metadata
    print(f"  分辨率: {video.resolution}")
    print(f"  时长: {video.duration_str}")
    print(f"  编码: {m.get('codec', 'N/A')} @ {m.get('fps', 0):.0f}fps")
    print()

    # 2. 提取帧
    print("提取关键帧（每2秒1帧）...")
    frames = extract_video_frames(video_path, interval_sec=2, max_frames=50)
    print(f"  提取了 {len(frames)} 帧\n")

    # 3. 建立索引
    print("CLIP 向量化...")
    engine = CLIPSearchEngine()
    engine.index_frames(Path(video_path).stem, frames)
    print(f"  已索引 {len(frames)} 帧\n")

    # 4. 搜索
    print(f"搜索: \"{query}\"")
    print("-" * 50)

    results = engine.search(query, top_k=5)
    for i, r in enumerate(results, 1):
        print(f"  {i}. [{r['timestamp_str']}] 相似度: {r['similarity']:.3f}")

    print(f"\n定位方式: 在剪辑软件中跳转到上述时间码即可")


if __name__ == '__main__':
    main()
