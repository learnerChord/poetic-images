# 图诗 · Poetic Images

给图片写诗的 Web 应用：上传一张照片，选择诗歌风格，AI 自动生成一首诗，并可下载「诗配画」图片。

技术路线是两步法：**视觉语言模型看图写描述 → 文本模型据此写诗**。

## 功能

- **上传写诗**：上传图片，选择五言/七言/绝句/律诗/古文/现代诗六种风格，实时生成诗歌
- **浏览诗库**：浏览 200 张图片的 6 风格预生成诗歌，以及 1797 条图片五维描述
- **诗配画下载**：把诗歌叠加到图片上，生成 PNG 下载

## 技术栈

| 组件 | 说明 |
| --- | --- |
| Python | 3.10 及以上 |
| Streamlit | 网页界面 |
| 通义千问（阿里云百炼） | `qwen3-vl-plus` 看图，`qwen-plus` 写诗 |
| Pillow | 诗配画图片合成 |
| Requests | 调用 API |

## 目录结构

```
poetic-images/
├── app.py                      # 主程序（Streamlit 入口）
├── requirements.txt            # Python 依赖
├── 启动网站.bat                 # Windows 一键启动脚本
├── Dockerfile                  # 可选的容器构建文件
├── utils/
│   ├── api_client.py           # 千问 API 客户端（两步法）
│   └── image_processor.py      # 诗配画合成
├── data/
│   ├── poems_200.json          # 200 张图 × 6 种风格的诗
│   ├── descriptions_1800.json  # 1797 条图片五维描述
│   └── statistics.json         # 数据统计
└── .streamlit/
    ├── config.toml             # 主题与端口配置
    └── secrets.toml.example    # Key 配置模板（真正的 secrets.toml 不入库）
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

Key 来自 [阿里云百炼控制台](https://bailian.console.aliyun.com/)。二选一：

**方式 A：配置文件（推荐）**

复制 `.streamlit/secrets.toml.example` 为 `.streamlit/secrets.toml`，填入：

```toml
QWEN_API_KEY = "你的真实Key"
```

**方式 B：环境变量**

```bash
# Windows (cmd)
set QWEN_API_KEY=你的真实Key
# macOS / Linux
export QWEN_API_KEY=你的真实Key
```

> `secrets.toml` 和 `.env` 都已在 `.gitignore` 中排除，不会被提交。请勿把真实 Key 写进任何代码或文档。

### 3. 运行

```bash
streamlit run app.py
```

Windows 用户也可以直接双击 `启动网站.bat`（会检查 Python、安装依赖、启动并打开浏览器）。

默认地址：http://localhost:8501

## 关于示例图片

仓库只包含代码和 JSON 数据，**不包含 2000 张训练图片**（体积约 1.5GB）。

- 「上传写诗」不依赖本地图片，可直接使用。
- 「浏览诗库」如果本地没有图片，会自动显示按色彩描述生成的渐变色块占位；把同名图片放到 `Train/` 目录后即可显示原图。

## 部署说明

GitHub 只负责存放代码，不能直接运行 Streamlit 应用。若需要公网访问，可部署到
Streamlit Community Cloud、Hugging Face Spaces 等平台，并在平台的 Secrets 设置中配置
`QWEN_API_KEY`，不要写进代码仓库。

## 课程信息

计算机视觉课程作业 · 图诗小组
