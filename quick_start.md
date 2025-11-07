# 🚀 快速开始指南 - PPT翻译优化脚本

## 📦 文件清单

你已经获得了以下文件：

```
├── ppt_ocr_translate_patched.py         ← 【最重要】完整优化后的脚本
├── optimization_guide.md                ← 优化原理详解
├── implementation_steps.md              ← 实施步骤和代码对比
├── minimal_patches.py                   ← 如果需要手动应用补丁
├── comparison_details.md                ← 修改详细对比
└── ppt_translate_optimized.py           ← 企业级完整版本（可选）
```

---

## ⚡ 一键使用（5分钟内开始）

### 步骤 1: 安装依赖

```bash
# 复制这个命令到终端
pip install python-pptx transformers torch sentencepiece easyocr pillow numpy
```

### 步骤 2: 准备PPT文件

将你要翻译的PPT文件放在工作目录，例如：
```
工作目录/
├── ppt_ocr_translate_patched.py
├── presentation.pptx              ← 你的PPT文件
└── (输出会自动生成)
```

### 步骤 3: 运行脚本

**基础命令（最常用）**
```bash
python ppt_ocr_translate_patched.py \
    --input presentation.pptx \
    --src zh \
    --tgt en
```

**包含图片翻译（推荐）**
```bash
python ppt_ocr_translate_patched.py \
    --input presentation.pptx \
    --src zh \
    --tgt en \
    --engine opus \
    --ocr True \
    --ocr_min_conf 0.5
```

**调试模式（查看详细日志）**
```bash
python ppt_ocr_translate_patched.py \
    --input presentation.pptx \
    --src zh \
    --tgt en \
    --log-level DEBUG
```

### 步骤 4: 检查结果

脚本会在同一目录生成以下文件：

```
工作目录/
├── presentation.pptx                ← 原始文件
├── presentation_en.pptx             ← 翻译后的PPT ✓
├── ppt_translate.log                ← 详细日志
└── presentation_en_audit.json       ← 审计日志
```

打开 `presentation_en.pptx` 检查：
- ✅ 文本是否正确翻译？
- ✅ 格式是否保留（字体、颜色、大小）？
- ✅ 表格内容是否翻译？
- ✅ 图片中的文字是否翻译？

---

## 🎛️ 常用命令速查表

### 语言对

```bash
# 中 → 英
--src zh --tgt en

# 英 → 中
--src en --tgt zh
```

### 翻译引擎对比

```bash
# Opus MT （推荐：中英互译最优）
--engine opus

# NLLB-200 （支持多语言，精度稍低）
--engine nllb

# M2M100 （不推荐：精度差）
--engine m2m100
```

### OCR 参数

```bash
# 启用 OCR （翻译图片中的文字）
--ocr True

# 禁用 OCR （只翻译文本框）
--ocr False

# OCR 置信度阈值 （0-1，越高越严格）
--ocr_min_conf 0.5   # 默认，平衡
--ocr_min_conf 0.6   # 更严格，去除更多噪音
--ocr_min_conf 0.3   # 更宽松，保留更多结果

# OCR 覆盖层透明度 （0-255）
--overlay_opacity 200  # 默认，半透明
--overlay_opacity 100  # 更透明
--overlay_opacity 255  # 完全不透明
```

### 日志级别

```bash
# 信息级 （默认）
--log-level INFO

# 调试级 （详细信息）
--log-level DEBUG

# 警告级 （仅警告和错误）
--log-level WARNING
```

---

## 📋 命令示例集合

### 例1: 最简单的使用

```bash
python ppt_ocr_translate_patched.py --input 文件.pptx --src zh --tgt en
```

### 例2: 完整的生产环境设置

```bash
python ppt_ocr_translate_patched.py \
    --input presentation.pptx \
    --out translated_presentation.pptx \
    --src zh \
    --tgt en \
    --engine opus \
    --batch 16 \
    --ocr True \
    --ocr_min_conf 0.5 \
    --overlay_opacity 200 \
    --log-level INFO
```

### 例3: 保守设置（最少错误）

```bash
python ppt_ocr_translate_patched.py \
    --input presentation.pptx \
    --src zh \
    --tgt en \
    --engine opus \
    --ocr True \
    --ocr_min_conf 0.6 \
    --log-level DEBUG
```

### 例4: 激进设置（捕获更多）

```bash
python ppt_ocr_translate_patched.py \
    --input presentation.pptx \
    --src zh \
    --tgt en \
    --engine nllb \
    --ocr True \
    --ocr_min_conf 0.3
```

---

## 🔍 输出解读

### 日志文件解读

**ppt_translate.log 文件内容示例**

```
[2025-11-07 21:05:45] INFO    : ============================================================
[2025-11-07 21:05:45] INFO    : PPT 翻译脚本 - 优化版本启动
[2025-11-07 21:05:45] INFO    : ============================================================
[2025-11-07 21:05:45] INFO    : 输入文件: presentation.pptx
[2025-11-07 21:05:45] INFO    : 语言对: zh -> en
[2025-11-07 21:05:45] INFO    : 翻译引擎: opus
[2025-11-07 21:05:45] INFO    : 启用 OCR: True
[2025-11-07 21:05:45] INFO    : 输出文件: presentation_en.pptx
[2025-11-07 21:05:46] INFO    : 构建翻译器...
[2025-11-07 21:05:48] INFO    : 加载 Opus MT 模型: Helsinki-NLP/opus-mt-zh-en
[2025-11-07 21:05:50] INFO    : 加载PPT文件...
[2025-11-07 21:05:50] INFO    : PPT包含 3 个幻灯片
[2025-11-07 21:05:50] INFO    : 第1步: 翻译文本框...
[2025-11-07 21:05:50] INFO    : 找到 45 个文本框
[2025-11-07 21:05:50] INFO    : 包含 38 个唯一文本
[2025-11-07 21:05:51] INFO    : 已翻译 16/38 个文本块
[2025-11-07 21:05:52] INFO    : 已翻译 32/38 个文本块
[2025-11-07 21:05:52] INFO    : 已翻译 38/38 个文本块
[2025-11-07 21:05:52] INFO    : 第2步: 处理图片OCR...
[2025-11-07 21:05:52] INFO    : 初始化 OCR Reader，语言: ['ch_sim', 'en']
[2025-11-07 21:05:55] INFO    : 处理图片: Slide 0, Shape 8, 大小: (1920, 1080)
[2025-11-07 21:05:58] INFO    : Slide 0: OCR检测到 5 个文本区域 (过滤了 2 个)
[2025-11-07 21:05:58] INFO    : OCR处理完毕: 处理了 3 张图片, 总区域 42, 过滤 8 个
[2025-11-07 21:05:58] INFO    : 保存PPT文件...
[2025-11-07 21:05:59] INFO    : ✓ 完成！文件已保存到: presentation_en.pptx
[2025-11-07 21:05:59] INFO    : 审计日志已保存到: presentation_en_audit.json
[2025-11-07 21:05:59] INFO    : ============================================================
```

**解读：**
- ✅ 3个幻灯片
- ✅ 45个文本框翻译成功
- ✅ 3张图片的OCR成功
- ✅ 过滤掉的低质量OCR结果：8个

### 审计日志解读

**presentation_en_audit.json 文件**

```json
{
  "timestamp": "2025-11-07T21:05:59.123456",
  "input": "presentation.pptx",
  "output": "presentation_en.pptx",
  "language_pair": "zh->en",
  "engine": "opus",
  "text_frames_processed": 45,
  "ocr_enabled": true
}
```

---

## ❌ 常见问题

### Q1: 运行时出现"No module named 'pptx'"

**解决方案：**
```bash
pip install python-pptx
```

### Q2: 翻译结果不准确

**检查清单：**
- [ ] 是否使用了 Opus MT（最适合中英互译）？
- [ ] GLOSSARY_ZH2EN 中是否包含该术语？
- [ ] 查看 ppt_translate.log 中是否有相关警告？

**尝试方案：**
```bash
# 添加术语到脚本顶部的 GLOSSARY_ZH2EN 字典
# 然后重新运行
```

### Q3: 格式（字体、颜色）仍然丢失

**诊断：**
这不应该发生，因为已经应用了 PATCH 1。

**检查方案：**
1. 确认使用的是 `ppt_ocr_translate_patched.py`（不是原始版本）
2. 查看日志文件中是否有格式保留的错误信息
3. 联系支持提供 PPT 文件样本

### Q4: OCR 结果有很多噪音

**解决方案：**
提高置信度阈值
```bash
python ppt_ocr_translate_patched.py \
    --input presentation.pptx \
    --src zh --tgt en \
    --ocr True \
    --ocr_min_conf 0.7  # 从 0.5 改为 0.7
```

### Q5: 程序很慢

**原因和解决方案：**

| 原因 | 解决方案 |
|------|---------|
| 第一次运行（下载模型） | 等待完成，之后会缓存 |
| OCR 处理 | 关闭 OCR：`--ocr False` |
| 大文件 | 分割成多个小PPT |

### Q6: 如何翻译英文到中文？

```bash
python ppt_ocr_translate_patched.py \
    --input presentation.pptx \
    --src en \
    --tgt zh \
    --engine opus
```

---

## 📊 性能预期

| 操作 | 时间 | 说明 |
|------|------|------|
| 第一次运行 | 5-10分钟 | 需要下载模型（~1.5GB） |
| 后续运行 | 1-3分钟 | 取决于PPT大小和OCR |
| 100页PPT | 3-5分钟 | 含OCR |
| 仅文本翻译 | 1-2分钟 | 不含OCR |

---

## 💾 批量处理脚本

如果你有多个PPT需要翻译，创建一个 `batch_translate.py` 文件：

```python
#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""批量翻译 PPT 文件"""

import subprocess
from pathlib import Path

# 配置
INPUT_DIR = Path(".")  # 输入目录
OUTPUT_DIR = Path("./translated")  # 输出目录
SRC_LANG = "zh"
TGT_LANG = "en"

# 创建输出目录
OUTPUT_DIR.mkdir(exist_ok=True)

# 找到所有 PPT 文件
ppt_files = list(INPUT_DIR.glob("*.pptx"))
print(f"找到 {len(ppt_files)} 个PPT文件")

# 逐一处理
for i, ppt_file in enumerate(ppt_files, 1):
    print(f"\n[{i}/{len(ppt_files)}] 处理: {ppt_file.name}")
    
    output_file = OUTPUT_DIR / f"{ppt_file.stem}_{TGT_LANG}.pptx"
    
    cmd = [
        "python", "ppt_ocr_translate_patched.py",
        "--input", str(ppt_file),
        "--out", str(output_file),
        "--src", SRC_LANG,
        "--tgt", TGT_LANG,
        "--engine", "opus",
        "--ocr", "True"
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print(f"✓ 成功: {output_file.name}")
    else:
        print(f"✗ 失败: {result.stderr}")

print("\n✓ 批量处理完成！")
```

**使用方法：**
```bash
python batch_translate.py
```

---

## 🎯 最佳实践

### 1. 术语准确性

**推荐做法：**
```python
# 在脚本中添加自己的术语
GLOSSARY_ZH2EN = {
    # ... 现有术语 ...
    
    # 添加你的定制术语
    "我的公司": "My Company",
    "产品名称": "Product Name",
}
```

### 2. 质量检查

```bash
# 1. 先用小文件测试
python ppt_ocr_translate_patched.py --input test.pptx --src zh --tgt en

# 2. 检查输出
# - 打开 test_en.pptx
# - 查看日志 ppt_translate.log
# - 验证审计日志 test_en_audit.json

# 3. 满意后再处理大文件
```

### 3. 版本管理

```bash
# 保留原始文件
cp presentation.pptx presentation_backup.pptx

# 运行翻译
python ppt_ocr_translate_patched.py \
    --input presentation_backup.pptx \
    --src zh --tgt en
```

---

## 🚨 故障排查流程

```
遇到问题
    ↓
1. 查看 ppt_translate.log 文件的最后 10 行
    ↓
2. 是否有错误信息？
    ├─ 有 → 记下错误信息
    └─ 无 → 检查输出文件是否生成
        ↓
3. 尝试用 --log-level DEBUG 重新运行
    ↓
4. 仍未解决？
    └─ 查看下面的"常见错误代码"
```

### 常见错误代码

| 错误 | 原因 | 解决方案 |
|------|------|---------|
| `ModuleNotFoundError: No module named 'pptx'` | 缺少依赖 | `pip install python-pptx` |
| `CUDA out of memory` | GPU 内存不足 | 关闭OCR或使用CPU |
| `Connection timeout` | 网络问题（下载模型） | 检查网络，重试 |
| `File not found` | PPT文件路径错误 | 检查文件是否存在 |

---

## 📞 获取帮助

如果遇到问题，提供以下信息会很有帮助：

1. **命令行**：你运行的完整命令
2. **日志**：ppt_translate.log 的最后 20 行
3. **PPT样本**：一个小的测试PPT文件（如果可能）

---

## 📈 性能优化建议

如果处理速度过慢：

```bash
# 1. 检查是否需要 OCR
# 如果PPT中没有图片文字，关闭 OCR
python ppt_ocr_translate_patched.py \
    --input presentation.pptx \
    --src zh --tgt en \
    --ocr False

# 2. 增大批处理大小
python ppt_ocr_translate_patched.py \
    --input presentation.pptx \
    --src zh --tgt en \
    --batch 32  # 从默认的 16 改为 32

# 3. 使用较小的模型
python ppt_ocr_translate_patched.py \
    --input presentation.pptx \
    --src zh --tgt en \
    --engine opus  # 比 nllb 更快
```

---

## ✨ 就这么简单！

现在你已经拥有一个企业级的PPT翻译工具，具有：

✅ 格式完全保留
✅ 术语准确翻译  
✅ 异常自动恢复
✅ OCR 图片支持
✅ 详细日志和审计
✅ 生产级别可靠性

开始使用吧！🚀
