# Smart DIT

基于 AI 的视频素材管理工具。自动提取元数据、按时间码分组、用自然语言搜索画面内容。

## 它能做什么

**元数据自动提取**
- 读取视频/图片的拍摄时间、相机型号、编码格式、分辨率
- 支持 NEF、CR2/CR3、ARW、MOV、MP4、MXF、R3D 等格式

**智能时间分组**
- 根据时间码 + 相机型号自动创建分组
- 可配置时间间隔阈值，识别不同的拍摄场次
- 一天拍了200条素材？自动帮你按拍摄时段归类

**AI 画面搜索**
- 输入自然语言（"笑脸"、"红衣服"、"户外风景"）定位到具体画面
- 返回精确的视频文件名 + 时间码
- 基于 CLIP 模型，无需训练，开箱即用

**景别分类**
- 自动识别大特写、特写、中景、全景、远景
- 零样本分类，不依赖预设规则

## 快速开始

```bash
# 克隆仓库
git clone https://github.com/yourname/smart-dit.git
cd smart-dit

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 运行示例
python examples/search_video.py /path/to/your/video.mp4
```

## 使用示例

### 1. 视频元数据提取

```python
from src.metadata import VideoFile

video = VideoFile("/path/to/video.mov")
print(video.metadata)
# {
#   'filename': 'DSC_6578.mov',
#   'width': 3840, 'height': 2160,
#   'duration': 13.7,
#   'codec': 'h264',
#   'creation_time': '2025-10-24T22:03:28Z',
#   ...
# }
```

### 2. 时间码分组

```python
from src.metadata import scan_and_group

groups = scan_and_group("/path/to/media/", gap_minutes=30)
for group_name, files in groups.items():
    print(f"{group_name}: {len(files)} 个文件")
# 2025-05-09_NIKON-Z-8/Session-01_11-22-to-11-31: 42 个文件
# 2025-05-09_NIKON-Z-8/Session-02_13-27-to-14-53: 131 个文件
```

### 3. AI 画面搜索

```python
from src.search import CLIPSearchEngine

engine = CLIPSearchEngine()
engine.index_video("/path/to/video.mp4", interval_sec=2)

results = engine.search("a person wearing red clothes")
for r in results:
    print(f"{r['video']} @ {r['timestamp_str']} (相似度: {r['similarity']:.3f})")
# DSC_6578.mov @ 00:06 (相似度: 0.289)
```

### 4. 景别分类

```python
from src.search import CLIPSearchEngine

engine = CLIPSearchEngine()
result = engine.classify_shot_type("/path/to/frame.jpg")
print(result['shot_type'])  # "特写"
```

## 项目结构

```
smart-dit/
├── src/
│   ├── __init__.py
│   ├── metadata.py      # 元数据提取 + 时间分组
│   ├── frames.py         # 视频帧提取
│   └── search.py         # CLIP 语义搜索引擎
├── examples/
│   ├── search_video.py   # 视频搜索示例
│   └── search_images.py  # 图片搜索示例
├── requirements.txt
├── README.md
└── LICENSE
```

## 依赖

- Python 3.9+
- PyTorch (CPU 版即可)
- CLIP (OpenAI)
- rawpy (处理 RAW 文件)
- Pillow

## 支持的格式

| 格式 | 类型 | 元数据 | 帧提取 | 搜索 |
|------|------|--------|--------|------|
| NEF | Nikon RAW | ✓ | ✓ | ✓ |
| CR2/CR3 | Canon RAW | ✓ | ✓ | ✓ |
| ARW | Sony RAW | ✓ | ✓ | ✓ |
| MOV | QuickTime | ✓ | ✓ | ✓ |
| MP4 | MPEG-4 | ✓ | ✓ | ✓ |
| MXF | 专业广播 | ✓ | ✓ | ✓ |
| R3D | RED | ✓ | ✓ | ✓ |
| BRAW | Blackmagic | ✓ | ✓ | ✓ |

## 工作原理

```
视频/图片文件
    │
    ├─ ffprobe / sips 提取元数据（时间码、机型、编码）
    │
    ├─ ffmpeg / rawpy 提取缩略图/关键帧
    │
    ├─ CLIP 将每帧编码为 512 维向量
    │
    ├─ 建立向量索引
    │
    └─ 用户输入 "红衣服" → CLIP 编码 → 余弦相似度 → 返回匹配帧 + 时间码
```

## License

MIT
