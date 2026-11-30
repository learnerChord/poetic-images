"""
千问 API 客户端
两步法：qwen3-vl-plus 看图描述 → qwen-plus 文本写诗
Prompt 与 1号 config.py 保持一致
"""
import requests
import base64
import json
from typing import Optional, Dict, Any


class QwenVLClient:
    """千问 API 客户端（两步法）"""

    API_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"

    VLM_MODEL = "qwen3-vl-plus"   # 看图 → 描述
    LLM_MODEL = "qwen-plus"       # 文本 → 写诗

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

    @staticmethod
    def encode_image(image_path: str) -> str:
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    @staticmethod
    def encode_image_bytes(image_bytes: bytes) -> str:
        return base64.b64encode(image_bytes).decode("utf-8")

    # ── 通用 VLM 调用（带图片）──
    def call_vlm(self, prompt: str, image_b64: str, model: str = None) -> Dict[str, Any]:
        """调用视觉语言模型（带图片）"""
        model = model or self.VLM_MODEL
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}},
                        {"type": "text", "text": prompt}
                    ]
                }
            ],
            "temperature": 0.7,
            "max_tokens": 1000
        }
        response = requests.post(self.API_URL, headers=self.headers, json=payload, timeout=120)
        if response.status_code != 200:
            raise Exception(f"API调用失败: {response.status_code}\n{response.text}")
        return response.json()

    # ── 通用 LLM 调用（纯文本，不带图片）──
    def call_llm(self, prompt: str, system: str = "", model: str = None) -> Dict[str, Any]:
        """调用文本模型（不带图片）"""
        model = model or self.LLM_MODEL
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "model": model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 1000
        }
        response = requests.post(self.API_URL, headers=self.headers, json=payload, timeout=120)
        if response.status_code != 200:
            raise Exception(f"API调用失败: {response.status_code}\n{response.text}")
        return response.json()

    # ── Prompt 1：5维度描述（与1号 config.py 5d方案一致）──
    def describe_image(self, image_b64: str) -> Dict[str, Any]:
        """
        用 qwen3-vl-plus 生成5维度描述
        输出: scene / subject / color / emotion / imagery / full_description
        """
        system = "你是一位专业的视觉分析助手。请仔细观察图片，按五个维度生成结构化的图像描述。"
        user = """请从以下五个维度描述这张图片（每个维度用一句话概括）：

1. **场景（Scene）**：图片拍摄的地点、时间、环境
2. **主体（Subject）**：图片中有什么人物/物体/动物，它们的位置关系
3. **色彩（Color）**：图片的主色调和色彩搭配
4. **情感（Emotion）**：图片传递的情绪和感受
5. **意境（Imagery）**：图片的整体氛围、意境或隐喻

要求：每个维度一句话，总计100-200字。用中文回答。

请将上述五个维度的描述整理为JSON格式：
```json
{
  "scene": "场景描述",
  "subject": "主体描述",
  "color": "色彩描述",
  "emotion": "情感描述",
  "imagery": "意境描述",
  "full_description": "五个维度拼接成的完整描述"
}
```"""
        # 先用 system + user 组合调用
        payload = {
            "model": self.VLM_MODEL,
            "messages": [
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}},
                        {"type": "text", "text": user}
                    ]
                }
            ],
            "temperature": 0.7,
            "max_tokens": 1000
        }
        response = requests.post(self.API_URL, headers=self.headers, json=payload, timeout=120)
        if response.status_code != 200:
            raise Exception(f"API调用失败: {response.status_code}\n{response.text}")
        return response.json()

    # ── Prompt 2：写诗（与1号 config.py 一致）──
    def write_poem(self, description: str, style: str = "现代诗") -> str:
        """
        用 qwen-plus 根据描述写诗（纯文本，不带图片）
        style: 五言古诗 / 七言古诗 / 五言绝句 / 七言律诗 / 古文 / 现代诗
        """
        system = "你是一位才华横溢的中国诗人。你擅长各种诗歌体裁，能根据图像描述创作出意境深远、文字优美的诗篇。"
        prompt = f"""请根据以下图像描述，创作一首「{style}」：

【图像描述】
{description}

【要求】
请根据上面的描述，创作一首{style}。
注意：
- 诗歌要贴合描述中的场景、色彩和情感
- 不要机械照搬描述中的词语，要有诗歌的意境升华
- 只输出诗的内容，不要加标题和解释"""
        result = self.call_llm(prompt, system=system)
        return result["choices"][0]["message"]["content"].strip()
