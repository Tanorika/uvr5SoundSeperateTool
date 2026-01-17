
# UVR5 Roformer 简易分离器

这是一个基于 Roformer 模型的人声伴奏分离工具，配有简单的图形界面。

## 📂 项目目录结构

请确保你的文件布局如下：

```text
.
├── bsroformer.py        # Roformer 核心加载器
├── converter.py         # GUI 主程序
├── mdxnet.py            # 辅助处理模块
├── vr.py                # 传统 VR 模型模块
├── uvr5_weights/        # 模型权重文件夹
│   ├── model_bs_roformer_ep_317_sdr_12.9755.ckpt
│   └── model_bs_roformer_ep_317_sdr_12.9755.yaml
├── lib/                 # 相关依赖库
└── bs_roformer/         # 模型架构定义

```
## ⬇️ 模型及配置文件下载

[模型下载](https://huggingface.co/Eddycrack864/Music-Source-Separation-Training/blob/main/model_bs_roformer_ep_317_sdr_12.9755.ckpt)(huggingface)
[配置文件下载](https://huggingface.co/Eddycrack864/Music-Source-Separation-Training/blob/main/model_bs_roformer_ep_317_sdr_12.9755.yaml)(huggingface)

## 🛠️ 环境要求 (Requirements)

运行本项目需要以下依赖：

* **Python 3.8+**
* **FFmpeg**: 必须安装并配置到系统环境变量，用于音视频格式转换。
* **依赖库**:
```bash
pip install torch moviepy pyyaml

```


*注：若使用 GPU 加速，请安装对应的 CUDA 版本的 PyTorch。*

## 🚀 启动运行

在项目根目录下，直接运行：

```bash
python converter.py

```

## 📖 使用说明

1. **加载模型**：程序启动后会自动从 `uvr5_weights` 加载预设的 Roformer 模型。
2. **选择文件**：支持多选音频（mp3, wav, flac）或视频（mp4, avi）文件。
3. **开始处理**：点击“开始处理”，程序会提取音频并进行 AI 分离。
4. **查看结果**：分离后的文件将自动保存在原文件目录下的 `separated` 文件夹内。
