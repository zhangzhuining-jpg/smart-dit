"""
CLIP 语义搜索引擎
用自然语言描述搜索视频/图片内容
"""

import numpy as np
from PIL import Image
from pathlib import Path

import clip
import torch


class CLIPSearchEngine:
    """基于 CLIP 的语义搜索引擎"""

    def __init__(self, model_name='ViT-B/32', cache_dir=None):
        """
        Args:
            model_name: CLIP 模型名称 (ViT-B/32, ViT-B/16, ViT-L/14 等)
            cache_dir: 模型缓存目录
        """
        self.device = "cuda" if torch.cuda.is_available() else "cpu"

        if cache_dir is None:
            cache_dir = Path(__file__).parent.parent / 'clip_cache'
        cache_dir = Path(cache_dir)
        cache_dir.mkdir(exist_ok=True)

        self.model, self.preprocess = clip.load(
            model_name, device=self.device, download_root=str(cache_dir)
        )

        self.index = {}  # name -> [{'embedding': ..., 'meta': ...}, ...]

    def _encode_image(self, image_path):
        """将图片编码为 CLIP 向量"""
        img = Image.open(image_path).convert('RGB')
        img_input = self.preprocess(img).unsqueeze(0).to(self.device)
        with torch.no_grad():
            embedding = self.model.encode_image(img_input)
            embedding = embedding / embedding.norm(dim=-1, keepdim=True)
        return embedding.cpu().numpy().flatten()

    def _encode_text(self, text):
        """将文本编码为 CLIP 向量"""
        tokens = clip.tokenize([text]).to(self.device)
        with torch.no_grad():
            embedding = self.model.encode_text(tokens)
            embedding = embedding / embedding.norm(dim=-1, keepdim=True)
        return embedding.cpu().numpy().flatten()

    def index_frames(self, name, frame_data):
        """
        索引一组帧

        Args:
            name: 索引名称（通常是视频文件名）
            frame_data: [{'path': ..., 'frame_index': ..., 'timestamp_sec': ..., 'timestamp_str': ..., 'video_source': ...}, ...]
        """
        entries = []
        for fd in frame_data:
            try:
                emb = self._encode_image(fd['path'])
                entries.append({
                    'embedding': emb,
                    'path': fd['path'],
                    'frame_index': fd.get('frame_index', 0),
                    'timestamp_sec': fd.get('timestamp_sec', 0),
                    'timestamp_str': fd.get('timestamp_str', ''),
                    'video_source': fd.get('video_source', ''),
                })
            except Exception as e:
                pass  # skip bad frames

        self.index[name] = entries
        return len(entries)

    def search(self, query_text, top_k=5):
        """
        自然语言搜索

        Args:
            query_text: 搜索词，如 "笑脸", "红衣服", "outdoor landscape"
            top_k: 返回前 k 个结果

        Returns:
            list: [{'name': ..., 'frame_index': ..., 'timestamp_str': ..., 'similarity': ..., ...}, ...]
        """
        text_emb = self._encode_text(query_text)

        results = []
        for name, entries in self.index.items():
            for entry in entries:
                similarity = float(np.dot(text_emb, entry['embedding']))
                results.append({
                    'name': name,
                    'frame_index': entry['frame_index'],
                    'timestamp_sec': entry['timestamp_sec'],
                    'timestamp_str': entry['timestamp_str'],
                    'path': entry['path'],
                    'video_source': entry['video_source'],
                    'similarity': similarity,
                })

        results.sort(key=lambda x: x['similarity'], reverse=True)
        return results[:top_k]

    def search_multi(self, query_texts, top_k=5):
        """多条件组合搜索"""
        tokens = clip.tokenize(query_texts).to(self.device)
        with torch.no_grad():
            embeddings = self.model.encode_text(tokens)
            embeddings = embeddings / embeddings.norm(dim=-1, keepdim=True)

        combined = embeddings.cpu().numpy().mean(axis=0)
        combined = combined / np.linalg.norm(combined)

        results = []
        for name, entries in self.index.items():
            for entry in entries:
                similarity = float(np.dot(combined, entry['embedding']))
                results.append({
                    'name': name,
                    'frame_index': entry['frame_index'],
                    'timestamp_sec': entry['timestamp_sec'],
                    'timestamp_str': entry['timestamp_str'],
                    'path': entry['path'],
                    'video_source': entry['video_source'],
                    'similarity': similarity,
                })

        results.sort(key=lambda x: x['similarity'], reverse=True)
        return results[:top_k]

    def classify_shot_type(self, image_path):
        """
        景别分类（零样本）

        Returns:
            dict: {'shot_type': ..., 'confidence': ..., 'scores': {...}}
        """
        shot_types = [
            "extreme close-up of a face, very tight framing",
            "close-up shot, face filling the frame",
            "medium close-up, head and shoulders",
            "medium shot, waist up",
            "full shot, whole body visible",
            "wide shot, person small in environment",
            "extreme wide shot, landscape or cityscape",
        ]
        shot_labels = ["大特写", "特写", "近景", "中景", "全景", "远景", "大远景"]

        img = Image.open(image_path).convert('RGB')
        img_input = self.preprocess(img).unsqueeze(0).to(self.device)
        text_tokens = clip.tokenize(shot_types).to(self.device)

        with torch.no_grad():
            img_features = self.model.encode_image(img_input)
            text_features = self.model.encode_text(text_tokens)
            img_features = img_features / img_features.norm(dim=-1, keepdim=True)
            text_features = text_features / text_features.norm(dim=-1, keepdim=True)
            similarities = (img_features @ text_features.T).squeeze()

        probs = similarities.softmax(dim=0).cpu().numpy()
        best_idx = probs.argmax()

        return {
            'shot_type': shot_labels[best_idx],
            'confidence': float(probs[best_idx]),
            'scores': {label: float(p) for label, p in zip(shot_labels, probs)},
        }
