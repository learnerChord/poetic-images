"""
图诗 - 给图片写诗
主应用入口
运行方式：streamlit run app.py
"""
import streamlit as st
from utils.api_client import QwenVLClient
from utils.image_processor import overlay_poem_on_image
from pathlib import Path
import json
import os

# ===== 页面配置 =====
st.set_page_config(
    page_title="图诗",
    page_icon="🖼️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ===== 样式 =====
st.markdown("""
<style>
    .main-header {
        text-align: center;
        padding: 2rem 0 1rem 0;
    }
    .main-header h1 {
        font-size: 2.5rem;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    .main-header p {
        color: #888;
        font-size: 1.1rem;
    }
    .poem-card {
        background: linear-gradient(135deg, #fdfcfb 0%, #e2d1c3 100%);
        border-radius: 15px;
        padding: 2rem;
        margin: 1rem 0;
        box-shadow: 0 4px 15px rgba(0,0,0,0.08);
        font-family: "KaiTi", "STKaiti", "楷体", serif;
    }
    .poem-card h3 {
        color: #8B4513;
        border-bottom: 2px solid #8B4513;
        padding-bottom: 0.5rem;
        margin-bottom: 1rem;
    }
    .poem-card .verse {
        font-size: 1.2rem;
        line-height: 2;
        color: #333;
    }
    .style-tag {
        display: inline-block;
        padding: 0.3rem 1rem;
        border-radius: 20px;
        font-size: 0.9rem;
        margin: 0.3rem;
    }
    .browse-image {
        border-radius: 10px;
        transition: transform 0.3s;
    }
    .browse-image:hover {
        transform: scale(1.02);
    }
    .style-selector-box {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        border-radius: 12px;
        padding: 1rem 1.5rem;
        margin-bottom: 1rem;
    }
    .desc-field {
        background: #f8f9fa;
        border-left: 3px solid #667eea;
        padding: 0.5rem 1rem;
        margin: 0.3rem 0;
        border-radius: 0 8px 8px 0;
        font-size: 0.95rem;
    }
</style>
""", unsafe_allow_html=True)

# ===== 风格配置（与1号数据一致）=====
STYLE_MAP = {
    "五言古诗": {"code": "五古", "desc": "五言，4-8句，古朴典雅"},
    "七言古诗": {"code": "七古", "desc": "七言，4-8句，流畅自然"},
    "五言绝句": {"code": "五绝", "desc": "五言绝句，4句，凝练隽永"},
    "七言律诗": {"code": "七律", "desc": "七言律诗，8句，对仗工整"},
    "古文":     {"code": "古文", "desc": "古风散文诗，3-6句"},
    "现代诗":   {"code": "现代诗", "desc": "自由诗体，6-12行，意象鲜明"},
}

# ===== 数据路径 =====
DATA_DIR = Path(__file__).parent / "data"
POEMS_FILE = DATA_DIR / "poems_200.json"
DESC_FILE = DATA_DIR / "descriptions_1800.json"
STATS_FILE = DATA_DIR / "statistics.json"

# ===== 数据加载 =====
@st.cache_data
def load_poems():
    """加载200张预生成的诗数据"""
    if POEMS_FILE.exists():
        with open(POEMS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


# 颜色关键词 → CSS颜色 映射表（基于中文色彩名）
COLOR_NAME_MAP = {
    "红": "#E74C3C", "朱": "#E74C3C", "赤": "#E74C3C", "绯": "#FF6B6B", "胭脂": "#C0392B",
    "橙": "#E67E22", "橘": "#E67E22", "杏": "#F39C12", "琥珀": "#D35400",
    "黄": "#F1C40F", "金": "#F1C40F", "土黄": "#D4AC0D", "鹅黄": "#F7DC6F", "明黄": "#FFD700",
    "绿": "#27AE60", "翠": "#27AE60", "碧": "#16A085", "草": "#52BE80", "墨绿": "#196F3D",
    "青": "#16A085", "靛": "#1ABC9C",
    "蓝": "#3498DB", "天蓝": "#5DADE2", "藏蓝": "#1B4F72", "靛蓝": "#2874A6",
    "紫": "#9B59B6", "紫红": "#AF7AC5",
    "粉": "#F5B7B1", "桃": "#F5B7B1", "玫": "#E91E63",
    "棕": "#935116", "咖": "#6E2C00", "驼": "#A04000",
    "灰": "#7F8C8D", "银": "#BDC3C7", "白": "#FDFEFE", "黑": "#17202A", "墨": "#212F3D",
    "米": "#F5F5DC", "米白": "#FAF0E6", "暖": "#E59866",
}


def extract_colors(color_text, n=3):
    """从色彩描述里提取1-3个主色"""
    if not color_text:
        return ["#3498DB", "#85C1E9", "#D6EAF8"]
    found = []
    for char in color_text:
        if char in COLOR_NAME_MAP and COLOR_NAME_MAP[char] not in found:
            found.append(COLOR_NAME_MAP[char])
            if len(found) >= n:
                break
    while len(found) < n:
        found.append("#BDC3C7")
    return found[:n]


def make_placeholder_html(item, height=220):
    """根据色彩描述生成渐变色块占位图"""
    fields = item.get("fields", {})
    color_text = fields.get("color", "")
    colors = extract_colors(color_text)
    image_id = item.get("image_id", "?")
    gradient = f"linear-gradient(135deg, {colors[0]} 0%, {colors[1]} 50%, {colors[2]} 100%)"
    imagery = fields.get("imagery", "")
    poetry_hint = (imagery[:18] + "…") if len(imagery) > 18 else imagery
    return f"""
    <div style="
        background: {gradient};
        border-radius: 12px;
        height: {height}px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        color: white;
        text-shadow: 0 2px 8px rgba(0,0,0,0.4);
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        overflow: hidden;
    ">
        <div style="font-size: 3.5rem; font-weight: 200; opacity: 0.9; letter-spacing: 0.1em;">
            #{image_id}
        </div>
        <div style="font-size: 0.75rem; opacity: 0.85; max-width: 80%; text-align: center; margin-top: 0.5rem; padding: 0 1rem;">
            {poetry_hint}
        </div>
    </div>
    """


@st.cache_data
def load_descriptions():
    """加载1800张描述数据"""
    if DESC_FILE.exists():
        with open(DESC_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

@st.cache_data
def load_stats():
    """加载统计信息"""
    if STATS_FILE.exists():
        with open(STATS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

# ===== 初始化API客户端 =====
@st.cache_resource
def init_client():
    api_key = os.environ.get("QWEN_API_KEY")
    if not api_key:
        try:
            api_key = st.secrets.get("QWEN_API_KEY", None)
        except Exception:
            api_key = None
    if api_key and api_key != "your-api-key-here":
        return QwenVLClient(api_key)
    return None

# ===== 侧边栏 =====
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/picture.png", width=60)
    st.markdown("## 图诗")
    st.markdown("*一图一诗，境由心生*")
    st.divider()

    page = st.radio(
        "导航",
        ["上传写诗", "浏览诗库", "关于"],
        label_visibility="collapsed"
    )

    st.divider()

    # 数据统计（用 markdown 替代 metric，避免旧浏览器 structuredClone 报错）
    stats = load_stats()
    if stats:
        st.markdown("### 数据统计")
        s = stats.get("stats", {})
        desc_ok = s.get('desc_success', 0)
        desc_total = s.get('total_images', 2000)
        poem_ok = s.get('poem_success', 0)
        st.markdown(f"""
        <div style="margin:0.5rem 0;">
            <div style="font-size:0.85rem;color:#666;">描述生成</div>
            <div style="font-size:1.3rem;font-weight:600;">{desc_ok} <span style="font-size:0.9rem;color:#888;font-weight:400;">/ {desc_total}</span></div>
        </div>
        <div style="margin:0.5rem 0;">
            <div style="font-size:0.85rem;color:#666;">诗歌生成</div>
            <div style="font-size:1.3rem;font-weight:600;">{poem_ok} <span style="font-size:0.9rem;color:#888;font-weight:400;">/ 200</span></div>
        </div>
        """, unsafe_allow_html=True)

    st.caption("© 2026 图诗 | 计算机视觉课程作业")

# ===== 页面1：上传写诗 =====
if page == "上传写诗":
    st.markdown('<div class="main-header"><h1>上传图片，让AI为你写诗</h1><p>上传一张照片，选择风格，千问3-VL-Plus 为你赋诗一首</p></div>', unsafe_allow_html=True)

    col1, col2 = st.columns([1, 1], gap="large")

    with col1:
        st.markdown("### 上传你的图片")
        uploaded_file = st.file_uploader(
            "支持 JPG、PNG、WEBP 格式（建议不超过 2MB）",
            type=["jpg", "jpeg", "png", "webp"],
            accept_multiple_files=False,
            key="uploader",
            label_visibility="collapsed"
        )

        if uploaded_file is not None:
            try:
                file_bytes = uploaded_file.getvalue()
                file_size_kb = len(file_bytes) / 1024
                if len(file_bytes) == 0:
                    st.error("文件读取失败，请重新选择图片。")
                elif file_size_kb > 5000:
                    st.warning(f"图片较大（{file_size_kb:.0f} KB），可能导致上传缓慢或失败。建议压缩到 2MB 以下。")
                    st.image(file_bytes, use_container_width=True)
                else:
                    st.image(file_bytes, use_container_width=True)
                    st.success(f"已上传：{uploaded_file.name}（{file_size_kb:.1f} KB）")
            except Exception as e:
                st.error(f"文件处理出错：{e}")

        st.markdown("### 选择诗歌风格")
        selected_style = st.selectbox(
            "",
            list(STYLE_MAP.keys()),
            index=5,  # 默认现代诗
            format_func=lambda x: f"{x} ({STYLE_MAP[x]['desc']})",
            label_visibility="collapsed"
        )

        st.markdown("")
        generate_btn = st.button(
            "生成诗歌",
            type="primary",
            use_container_width=True,
            disabled=(uploaded_file is None)
        )

    with col2:
        st.markdown("### 生成的诗歌")

        if generate_btn and uploaded_file:
            client = init_client()
            if client is None:
                st.warning("API Key 未配置。请设置环境变量 QWEN_API_KEY，或在 .streamlit/secrets.toml 中填入 QWEN_API_KEY。")
            else:
                try:
                    image_b64 = QwenVLClient.encode_image_bytes(uploaded_file.getvalue())

                    # 步骤1：千问看图
                    with st.spinner("千问正在看图，分析画面..."):
                        desc_result = client.describe_image(image_b64)

                    raw_text = desc_result["choices"][0]["message"]["content"]

                    # 解析描述JSON
                    try:
                        # 尝试从markdown代码块中提取JSON
                        import re
                        json_match = re.search(r'```json\s*(.*?)\s*```', raw_text, re.DOTALL)
                        if json_match:
                            desc_json = json.loads(json_match.group(1))
                        else:
                            desc_json = json.loads(raw_text)
                        description = desc_json.get("full_description", raw_text)
                    except (json.JSONDecodeError, AttributeError):
                        desc_json = {"raw": raw_text}
                        description = raw_text

                    # 步骤2：千问写诗（纯文本，不带图片）
                    with st.spinner(f"正在创作{selected_style}..."):
                        poem_text = client.write_poem(description, selected_style)

                    # 展示诗
                    st.markdown(f"""
                    <div class="poem-card">
                        <h3>《图诗》</h3>
                        <div class="verse">
                            {poem_text.replace(chr(10), '<br>')}
                        </div>
                        <p style="text-align:right;color:#888;margin-top:1rem;">—— 图诗 AI · {selected_style}</p>
                    </div>
                    """, unsafe_allow_html=True)

                    # 诗配画下载
                    poem_image_bytes = overlay_poem_on_image(uploaded_file.getvalue(), poem_text, selected_style)
                    st.download_button(
                        label="下载诗配画",
                        data=poem_image_bytes,
                        file_name="poem_image.png",
                        mime="image/png",
                    )

                    # 技术细节
                    with st.expander("查看图片描述（5维度分析）"):
                        if "scene" in desc_json:
                            for key, label in [("scene", "场景"), ("subject", "主体"), ("color", "色彩"), ("emotion", "情感"), ("imagery", "意境")]:
                                if key in desc_json:
                                    st.markdown(f"""
                                    <div class="desc-field">
                                        <strong>{label}</strong>：{desc_json[key]}
                                    </div>
                                    """, unsafe_allow_html=True)
                        else:
                            st.text(raw_text)

                except Exception as e:
                    st.error(f"生成失败：{str(e)}")
                    st.caption("请检查 API Key 是否正确，网络是否正常。")

        else:
            st.info("请先上传图片并选择风格，然后点击「生成诗歌」按钮。")

# ===== 页面2：浏览诗库 =====
elif page == "浏览诗库":
    st.markdown('<div class="main-header"><h1>诗库浏览</h1><p>浏览预生成的图片描述与诗歌（含原始图片）</p></div>', unsafe_allow_html=True)

    view_mode = st.radio(
        "浏览内容",
        ["诗库（200张 · 含6种风格诗）", "全部描述（1797张 · 仅描述）"],
        horizontal=True,
        label_visibility="collapsed"
    )
    show_poems = view_mode.startswith("诗库")
    browse_data = load_poems() if show_poems else load_descriptions()

    if not browse_data:
        st.warning("数据未加载。请确认 data 目录下的 JSON 文件存在。")
    else:
        if show_poems:
            filter_style = st.selectbox(
                "筛选诗歌风格",
                ["全部"] + list(STYLE_MAP.keys()),
                index=0
            )
        else:
            filter_style = "全部"

        # 分页
        page_size = 6
        total = len(browse_data)
        total_pages = (total + page_size - 1) // page_size
        page_num = st.number_input("页码", 1, total_pages, 1)
        start = (page_num - 1) * page_size
        end = min(start + page_size, total)

        st.caption(f"共 {total} 条数据，第 {page_num}/{total_pages} 页")

        # 展示数据
        for item in browse_data[start:end]:
            st.markdown("---")
            col_img, col_content = st.columns([1, 2])

            with col_img:
                # 图片（如果本地有的话）
                img_path = item.get("image_path", "")
                # 尝试找本地图片
                local_img = None
                if img_path:
                    # 尝试在项目目录下找对应的图片
                    img_name = Path(img_path).name
                    for search_dir in [DATA_DIR.parent / "Train", DATA_DIR.parent / "images"]:
                        candidate = search_dir / img_name
                        if candidate.exists():
                            local_img = str(candidate)
                            break

                if local_img and os.path.exists(local_img):
                    st.image(local_img, use_container_width=True)
                else:
                    # 用色彩描述生成渐变色块占位
                    st.markdown(make_placeholder_html(item), unsafe_allow_html=True)
                    st.caption(f"图片 #{item.get('image_id', '?')} · 色彩占位")

            with col_content:
                fields = item.get("fields", {})
                if fields:
                    st.markdown("**图片描述（5维度）**")
                    for key, label in [("scene", "场景"), ("subject", "主体"), ("color", "色彩"), ("emotion", "情感"), ("imagery", "意境")]:
                        if key in fields:
                            st.markdown(f"""
                            <div class="desc-field">
                                <strong>{label}</strong>：{fields[key]}
                            </div>
                            """, unsafe_allow_html=True)

                # 展示诗（仅诗库模式）
                if show_poems:
                    poems = item.get("poems", {})
                    if poems:
                        for style_name, poem_text in poems.items():
                            # 如果选了筛选风格，只显示对应的
                            if filter_style != "全部" and style_name != filter_style:
                                continue

                            with st.expander(f"《{style_name}》", expanded=(filter_style != "全部")):
                                st.markdown(f"""
                                <div class="poem-card">
                                    <div class="verse">
                                        {poem_text.replace(chr(10), '<br>')}
                                    </div>
                                    <p style="text-align:right;color:#888;margin-top:1rem;">—— {style_name}</p>
                                </div>
                                """, unsafe_allow_html=True)

# ===== 页面3：关于 =====
elif page == "关于":
    st.markdown('<div class="main-header"><h1>关于图诗</h1></div>', unsafe_allow_html=True)

    col1, col2 = st.columns([2, 1])

    with col1:
        st.markdown("""
        ### 项目简介

        **图诗** 是一个基于视觉语言大模型的"给图片写诗"应用。
        用户上传一张图片，AI 就能为其创作一首优美的诗歌。

        ### 技术架构

        - **看图模型**：千问3-VL-Plus（阿里通义千问）
        - **写诗模型**：千问Plus（文本模型，速度快成本低）
        - **前端框架**：Streamlit
        - **技术路线**：两步法 —— VLM 看图描述 → LLM 写诗

        ### 数据集

        - 2000张训练图片（5维度描述）
        - 前200张预生成6种风格的诗
        - 三种描述方案：5维度 / 3维度 / 自由描述
        """)

    with col2:
        st.markdown("""
        ### 技术栈

        - Python 3.13+
        - Streamlit
        - 千问3-VL-Plus API
        - 千问Plus API
        - Pillow（图像处理）
        - Requests（HTTP）

        ### 文档

        - README.md
        - LaTeX 报告
        """)

# ===== 页脚 =====
st.divider()
st.caption("图诗 | 计算机视觉课程作业 | 基于千问3-VL-Plus + 千问Plus")
