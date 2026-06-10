"""
元数据提取模块
从视频和图片文件中提取拍摄时间、相机型号、编码等信息
"""

import subprocess
import json
from pathlib import Path
from datetime import datetime
from collections import defaultdict


# ffmpeg/ffprobe 路径（优先使用本地安装，其次使用系统路径）
FFPROBE = _find_ffprobe()


def _find_ffprobe():
    """查找 ffprobe 可执行文件"""
    # 项目内
    local = Path(__file__).parent.parent / 'bin' / 'ffprobe'
    if local.exists():
        return str(local)
    # 系统路径
    import shutil
    system = shutil.which('ffprobe')
    if system:
        return system
    return 'ffprobe'  # fallback


class VideoFile:
    """视频文件元数据提取"""

    def __init__(self, filepath):
        self.path = Path(filepath)
        self.filename = self.path.name
        self.metadata = {}
        self._extract()

    def _extract(self):
        try:
            result = subprocess.run(
                [FFPROBE, '-v', 'quiet', '-print_format', 'json',
                 '-show_format', '-show_streams', str(self.path)],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode != 0:
                return

            data = json.loads(result.stdout)
            fmt = data.get('format', {})

            self.metadata = {
                'filename': self.filename,
                'filepath': str(self.path),
                'format': fmt.get('format_name', ''),
                'duration': float(fmt.get('duration', 0)),
                'size_mb': round(int(fmt.get('size', 0)) / (1024 * 1024), 1),
                'bit_rate': int(fmt.get('bit_rate', 0)),
                'creation_time': fmt.get('tags', {}).get('creation_time', ''),
                'encoder': fmt.get('tags', {}).get('encoder', ''),
            }

            for stream in data.get('streams', []):
                if stream['codec_type'] == 'video':
                    fps_raw = stream.get('r_frame_rate', '0/1')
                    fps = eval(fps_raw) if '/' in str(fps_raw) else float(fps_raw)
                    self.metadata.update({
                        'width': stream.get('width', 0),
                        'height': stream.get('height', 0),
                        'codec': stream.get('codec_name', ''),
                        'fps': fps,
                    })
                    break

        except Exception as e:
            self.metadata = {'error': str(e)}

    @property
    def duration_str(self):
        dur = self.metadata.get('duration', 0)
        return f"{int(dur // 60)}:{int(dur % 60):02d}"

    @property
    def resolution(self):
        w, h = self.metadata.get('width', 0), self.metadata.get('height', 0)
        label = ''
        if w >= 3840:
            label = '4K'
        elif w >= 1920:
            label = '1080p'
        return f"{w}x{h}" + (f" ({label})" if label else '')


class ImageFile:
    """图片文件元数据提取（使用 macOS sips）"""

    def __init__(self, filepath):
        self.path = Path(filepath)
        self.filename = self.path.name
        self.metadata = {}
        self._extract()

    def _extract(self):
        try:
            result = subprocess.run(
                ['sips', '-g', 'creation', '-g', 'make', '-g', 'model', str(self.path)],
                capture_output=True, text=True, timeout=5
            )
            self.metadata = {
                'filename': self.filename,
                'filepath': str(self.path),
                'size_mb': round(self.path.stat().st_size / (1024 * 1024), 2),
            }
            for line in result.stdout.split('\n'):
                line = line.strip()
                if 'creation:' in line:
                    try:
                        self.metadata['creation'] = datetime.strptime(
                            line.split('creation:')[1].strip(), '%Y:%m:%d %H:%M:%S'
                        ).isoformat()
                    except ValueError:
                        self.metadata['creation'] = line.split('creation:')[1].strip()
                elif 'make:' in line:
                    self.metadata['make'] = line.split('make:')[1].strip()
                elif 'model:' in line:
                    self.metadata['model'] = line.split('model:')[1].strip()
        except Exception as e:
            self.metadata = {'error': str(e)}


def scan_and_group(source_dir, gap_minutes=30, extensions=None):
    """
    扫描目录并按时间 + 机型自动分组

    Args:
        source_dir: 源目录路径
        gap_minutes: 时间间隔阈值（分钟），超过则视为新的拍摄场次
        extensions: 要扫描的文件扩展名列表

    Returns:
        dict: { group_name: [file_info, ...] }
    """
    if extensions is None:
        extensions = {'.nef', '.cr2', '.cr3', '.arw', '.raf', '.orf', '.rw2', '.dng',
                      '.r3d', '.braw', '.mov', '.mp4', '.mxf', '.avi'}

    source_dir = Path(source_dir)
    files = []

    for filepath in sorted(source_dir.rglob('*')):
        if filepath.is_file() and filepath.suffix.lower() in extensions:
            if filepath.suffix.lower() in {'.mov', '.mp4', '.mxf', '.avi', '.r3d', '.braw'}:
                vf = VideoFile(filepath)
                creation = vf.metadata.get('creation_time', '')
                model = vf.metadata.get('encoder', 'Unknown')
            else:
                ef = ImageFile(filepath)
                creation = ef.metadata.get('creation', '')
                model = ef.metadata.get('model', 'Unknown')

            if creation:
                try:
                    dt = datetime.fromisoformat(creation.replace('Z', '+00:00'))
                except:
                    try:
                        dt = datetime.strptime(creation[:19], '%Y-%m-%dT%H:%M:%S')
                    except:
                        continue
                files.append({
                    'filepath': str(filepath),
                    'filename': filepath.name,
                    'datetime': dt,
                    'date': dt.strftime('%Y-%m-%d'),
                    'time': dt.strftime('%H:%M:%S'),
                    'model': model.replace(' ', '-'),
                })

    # 分组
    date_model = defaultdict(list)
    for f in files:
        date_model[(f['date'], f['model'])].append(f)

    groups = {}
    for (date, model), group_files in date_model.items():
        group_files.sort(key=lambda x: x['datetime'])

        sessions = []
        current = [group_files[0]]
        for i in range(1, len(group_files)):
            diff = (group_files[i]['datetime'] - group_files[i - 1]['datetime']).total_seconds() / 60
            if diff <= gap_minutes:
                current.append(group_files[i])
            else:
                sessions.append(current)
                current = [group_files[i]]
        sessions.append(current)

        for idx, session in enumerate(sessions, 1):
            start = session[0]['time'].replace(':', '-')[:8]
            end = session[-1]['time'].replace(':', '-')[:8]
            name = f"{date}_{model}"
            if len(sessions) > 1:
                name += f"/Session-{idx:02d}_{start}-to-{end}"
            groups[name] = session

    return groups
