"""
帧提取模块
从视频文件中按固定间隔提取关键帧
从 RAW 文件中提取缩略图
"""

import subprocess
from pathlib import Path


# ffmpeg 路径
FFMPEG = _find_ffmpeg()


def _find_ffmpeg():
    """查找 ffmpeg 可执行文件"""
    local = Path(__file__).parent.parent / 'bin' / 'ffmpeg'
    if local.exists():
        return str(local)
    import shutil
    system = shutil.which('ffmpeg')
    if system:
        return system
    return 'ffmpeg'


def extract_video_frames(video_path, output_dir=None, interval_sec=2, max_frames=100, scale=512):
    """
    从视频提取关键帧

    Args:
        video_path: 视频文件路径
        output_dir: 输出目录（默认在视频同目录下创建 frames 子目录）
        interval_sec: 提取间隔（秒）
        max_frames: 最大帧数
        scale: 输出图片宽度（高度按比例缩放）

    Returns:
        list: [{'path': ..., 'frame_index': ..., 'timestamp_sec': ..., 'timestamp_str': ...}, ...]
    """
    video_path = Path(video_path)

    if output_dir is None:
        output_dir = video_path.parent / f"{video_path.stem}_frames"
    else:
        output_dir = Path(output_dir) / video_path.stem

    output_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        FFMPEG, '-i', str(video_path),
        '-vf', f'fps=1/{interval_sec},scale={scale}:-1',
        '-q:v', '2',
        '-frames:v', str(max_frames),
        str(output_dir / 'frame_%04d.jpg'),
        '-y'
    ]

    subprocess.run(cmd, capture_output=True, timeout=300)

    frames = sorted(output_dir.glob('frame_*.jpg'))
    frame_data = []
    for i, frame_path in enumerate(frames):
        ts = i * interval_sec
        frame_data.append({
            'path': str(frame_path),
            'frame_index': i + 1,
            'timestamp_sec': ts,
            'timestamp_str': f"{int(ts // 60):02d}:{int(ts % 60):02d}",
            'video_source': str(video_path),
        })

    return frame_data


def extract_raw_thumbnail(raw_path, output_dir=None, max_size=512):
    """
    从 RAW 文件提取缩略图

    Args:
        raw_path: RAW 文件路径（NEF, CR2, ARW 等）
        output_dir: 输出目录
        max_size: 最大尺寸

    Returns:
        Path: 缩略图路径，失败返回 None
    """
    import rawpy
    from PIL import Image

    raw_path = Path(raw_path)

    if output_dir is None:
        output_dir = raw_path.parent / 'thumbnails'
    else:
        output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        with rawpy.imread(str(raw_path)) as raw:
            try:
                thumb = raw.extract_thumb()
                thumb_path = output_dir / f"{raw_path.stem}_thumb.jpg"

                if thumb.format == rawpy.ThumbFormat.JPEG:
                    with open(thumb_path, 'wb') as f:
                        f.write(thumb.data)
                elif thumb.format == rawpy.ThumbFormat.BITMAP:
                    Image.fromarray(thumb.data).save(str(thumb_path), quality=85)
            except:
                rgb = raw.postprocess(
                    use_camera_wb=True, half_size=True,
                    no_auto_bright=True, output_bps=8
                )
                img = Image.fromarray(rgb)
                img.thumbnail((max_size, max_size), Image.LANCZOS)
                thumb_path = output_dir / f"{raw_path.stem}_thumb.jpg"
                img.save(str(thumb_path), quality=85)

            return thumb_path

    except Exception as e:
        print(f"缩略图提取失败 {raw_path.name}: {e}")
        return None
