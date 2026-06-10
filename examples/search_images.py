#!/usr/bin/env python3
"""
示例：对图片目录进行 AI 语义搜索

用法：
    python examples/search_images.py /path/to/photos/
    python examples/search_images.py /path/to/photos/ "sunset golden hour"
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.frames import extract_raw_thumbnail
from src.search import CLIPSearchEngine


def main():
    if len(sys.argv) < 2:
        print("用法: python search_images.py <图片目录> [搜索词]")
        sys.exit(1)

    photos_dir = Path(sys.argv[1])
    query = sys.argv[2] if len(sys.argv) > 2 else "outdoor landscape"

    # 1. 提取缩略图
    print(f"\n扫描: {photos_dir}")
    raw_files = []
    for ext in ['*.NEF', '*.nef', '*.CR2', '*.CR3', '*.ARW', '*.arw']:
        raw_files.extend(photos_dir.rglob(ext))

    print(f"找到 {len(raw_files)} 个 RAW 文件")

    if not raw_files:
        print("未找到 RAW 文件")
        sys.exit(1)

    thumb_dir = photos_dir / '.thumbs'
    print("提取缩略图...")
    thumbnails = []
    for rf in raw_files[:20]:  # 限制数量
        thumb = extract_raw_thumbnail(rf, thumb_dir)
        if thumb:
            thumbnails.append({
                'path': str(thumb),
                'source': str(rf),
            })
    print(f"  提取了 {len(thumbnails)} 个缩略图\n")

    # 2. 建立索引
    print("CLIP 向量化...")
    engine = CLIPSearchEngine()

    frame_data = [
        {'path': t['path'], 'frame_index': i, 'timestamp_sec': 0,
         'timestamp_str': '', 'video_source': t['source']}
        for i, t in enumerate(thumbnails)
    ]
    engine.index_frames('photos', frame_data)

    # 3. 搜索
    print(f"\n搜索: \"{query}\"")
    print("-" * 50)

    results = engine.search(query, top_k=5)
    for i, r in enumerate(results, 1):
        source = Path(r['video_source']).name
        print(f"  {i}. {source} (相似度: {r['similarity']:.3f})")

    # 4. 景别分类
    print(f"\n景别分类（前3张）")
    print("-" * 50)
    for t in thumbnails[:3]:
        result = engine.classify_shot_type(t['path'])
        print(f"  {Path(t['source']).name}: {result['shot_type']} ({result['confidence']:.0%})")


if __name__ == '__main__':
    main()
