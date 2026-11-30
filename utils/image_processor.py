"""
图片处理工具
用于将诗歌文字叠加到图片上（诗配画功能）
"""
from PIL import Image, ImageDraw, ImageFont
import io
from pathlib import Path
from typing import Optional


def overlay_poem_on_image(
    image_bytes: bytes,
    poem_text: str,
    style_name: str = "",
    font_size: int = 28,
    text_color: tuple = (255, 255, 255),
    overlay_opacity: float = 0.5
) -> bytes:
    """
    将诗歌叠加到图片上，生成"诗配画"

    参数:
        image_bytes: 原始图片的字节数据
        poem_text: 诗歌文本
        style_name: 风格名称（用于标注）
        font_size: 字体大小
        text_color: 文字颜色 (R, G, B)
        overlay_opacity: 底部遮罩的不透明度 (0-1)

    返回:
        合成后的图片字节数据 (PNG格式)
    """
    # 打开原始图片
    img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")

    # --- 方案A：底部半透明遮罩 + 文字 ---
    # 创建遮罩层
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # 底部遮罩区域（图片下1/3）
    mask_height = img.height // 3
    mask_top = img.height - mask_height

    # 绘制半透明黑色遮罩
    draw.rectangle(
        [(0, mask_top), (img.width, img.height)],
        fill=(0, 0, 0, int(255 * overlay_opacity))
    )

    # 合并遮罩
    img = Image.alpha_composite(img, overlay)

    # --- 绘制文字 ---
    draw = ImageDraw.Draw(img)

    # 尝试加载中文字体
    try:
        # Windows 常用中文字体路径
        font_paths = [
            "C:/Windows/Fonts/STKAITI.TTF",   # 华文楷体
            "C:/Windows/Fonts/SIMKAI.TTF",     # 楷体
            "C:/Windows/Fonts/simkai.ttf",
            "C:/Windows/Fonts/msyh.ttc",       # 微软雅黑
            "C:/Windows/Fonts/simsun.ttc",     # 宋体
        ]
        font = None
        for fp in font_paths:
            if Path(fp).exists():
                font = ImageFont.truetype(fp, font_size)
                break
        if font is None:
            font = ImageFont.load_default()
    except Exception:
        font = ImageFont.load_default()

    # 分行处理诗歌文本
    lines = poem_text.strip().split("\n")
    line_height = font_size + 10
    total_height = len(lines) * line_height + 10
    text_start_y = mask_top + (mask_height - total_height) // 2

    for i, line in enumerate(lines):
        line = line.strip()
        if not line:
            continue
        # 居中绘制
        bbox = draw.textbbox((0, 0), line, font=font)
        text_width = bbox[2] - bbox[0]
        x = (img.width - text_width) // 2
        y = text_start_y + i * line_height
        draw.text((x, y), line, fill=text_color, font=font)

    # 如果有风格标注，画在右上角
    if style_name:
        tag_font_size = max(font_size - 6, 14)
        try:
            tag_font = ImageFont.truetype(font.path, tag_font_size)
        except Exception:
            tag_font = font
        tag_text = f"「{style_name}」"
        bbox = draw.textbbox((0, 0), tag_text, font=tag_font)
        draw.text(
            (img.width - bbox[2] - 20, img.height - 40),
            tag_text,
            fill=(255, 255, 255, 180),
            font=tag_font
        )

    # 转换为RGB（去掉透明通道用于输出）
    output_img = img.convert("RGB")

    # 输出为PNG字节
    output_buffer = io.BytesIO()
    output_img.save(output_buffer, format="PNG")
    return output_buffer.getvalue()
