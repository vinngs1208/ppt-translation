# -*- coding: utf-8 -*-
"""
ppt_ocr_translate_patched.py
PPT翻译脚本 - 应用所有优化补丁的完整版本

核心优化：
1. PATCH 1: 格式保留 - write_textframe_preserved()
2. PATCH 2: 智能术语保护 - _protect_one_improved()
3. PATCH 3: 异常处理 - translate_text_block_robust()
4. PATCH 4: 改进OCR - process_pictures_with_ocr_improved()
5. PATCH 5: 日志系统 - setup_translation_logger()

使用方式完全兼容原始脚本，只需运行相同的命令即可获得更好的效果。

Install once:
    pip install python-pptx transformers torch sentencepiece easyocr pillow numpy sacremoses

Run:
    python ppt_ocr_translate_patched.py --input your.pptx --src zh --tgt en --engine opus --ocr True
"""

import argparse
import re
import logging
from pathlib import Path
from io import BytesIO
from datetime import datetime
from typing import List, Tuple, Dict, Optional
import json

import numpy as np
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM, pipeline
from PIL import Image, ImageDraw, ImageFont
import easyocr


# ============ PATCH 5: 日志系统 ============
def setup_translation_logger(log_file="ppt_translate.log", level=logging.INFO):
    """设置结构化日志系统"""
    logger = logging.getLogger('PPT_Translation')
    
    # 避免重复添加处理器
    if logger.handlers:
        return logger
    
    logger.setLevel(level)
    
    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)-8s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # 文件处理器
    if log_file:
        try:
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(logging.DEBUG)
            file_formatter = logging.Formatter(
                '[%(asctime)s] %(levelname)-8s [%(funcName)s]: %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            file_handler.setFormatter(file_formatter)
            logger.addHandler(file_handler)
        except Exception as e:
            logger.warning(f"无法创建日志文件: {e}")
    
    return logger


# 初始化全局日志
logger = setup_translation_logger()


# ============ 原始术语数据 ============
TERMS_DO_NOT_TRANSLATE = [
    "TrustDecision","A-Score","B-Score","C-Score","SDK","API","KYC","AML",
    "A/B test","AB test","MFA","OTP","OCR","RAG","LTV","ROI",
    "Champion-Challenger","Device ID","Device Fingerprint","ATO","BOT",
    "BSP ASTERisC","NCB","BOL","RFC","CURP","IMSS","NDA","PoC","UAT"
]

GLOSSARY_ZH2EN = {
    "风控": "risk control",
    "风险控制": "risk control",
    "反欺诈": "anti-fraud",
    "风险管理": "risk management",
    "风险引擎": "risk engine",
    "决策引擎": "decision engine",
    "规则引擎": "rule engine",
    "评分卡": "scorecard",
    "风险评分": "risk score",
    "命中规则": "triggered rule",
    "黑名单": "blacklist",
    "白名单": "whitelist",
    "灰名单": "graylist",
    "贷前": "pre-loan",
    "贷中": "in-loan",
    "贷后": "post-loan",
    "授信": "credit approval",
    "信贷": "credit",
    "提额": "credit limit increase",
    "反洗钱": "anti-money laundering",
    "设备指纹": "device fingerprint",
    "设备指纹SDK": "device fingerprint SDK",
    "账户接管": "account takeover",
    "交易对手": "counterparty",
    "多因子认证": "multi-factor authentication",
    "人工审核": "manual review",
    "自动化审核": "automated review",
    "阈值": "threshold",
    "召回率": "recall",
    "准确率": "precision",
    "误报": "false positive",
    "漏报": "false negative",
    "拦截": "block",
    "放行": "approve",
    "拒绝": "reject",
    "审核通过": "approved",
    "名单库": "list repository",
    "外部黑名单": "external blacklist",
    "内部黑名单": "internal blacklist",
    "行为分析": "behavior analytics",
    "设备画像": "device profiling",
    "用户画像": "user profiling",
    "图谱": "graph",
    "团伙": "ring",
    "羊毛党": "bonus abuser",
    "撞库": "credential stuffing",
    "钓鱼": "phishing",
    "短信钓鱼": "smishing",
    "机器人": "bot",
    "模拟器": "emulator",
    "越狱": "jailbreak",
    "风控策略": "risk policy",
    "规则策略": "rule policy",
    "模型策略": "model policy",
}

GLOSSARY_EN2ZH = {v: k for k, v in GLOSSARY_ZH2EN.items()}


# ============ 文本处理函数 ============

def sent_split(text: str) -> List[str]:
    """将文本分割为句子"""
    _SENT_SPLIT = re.compile(r'(?<=[。！？!?;；:：])\s*|\n+')
    parts = _SENT_SPLIT.split(text)
    return [p.strip() for p in parts if p and p.strip()]


# ============ PATCH 2: 智能术语保护 ============

def _protect_one_improved(text: str, src: str, tgt: str) -> Tuple[str, List[Tuple[str, str]]]:
    """
    改进的术语保护 - 按优先级和长度排序处理术语
    
    返回: (保护后的文本, [(占位符, 真实翻译), ...])
    """
    protected = text
    restore = []
    ph_index = 0
    
    # 构建优先级列表：(源术语, 目标翻译, 类型)
    priority_list = []
    
    # 第1优先级：不翻译的术语（最高）
    for term in TERMS_DO_NOT_TRANSLATE:
        priority_list.append((term, term, 'dnt'))
    
    # 第2优先级：方向特定的词汇表
    if src == "zh" and tgt == "en":
        for k, v in GLOSSARY_ZH2EN.items():
            priority_list.append((k, v, 'gloss'))
    elif src == "en" and tgt == "zh":
        for k, v in GLOSSARY_EN2ZH.items():
            priority_list.append((k, v, 'gloss'))
    
    # ✓ 优化：按长度降序排序（最长的先处理，避免包含关系问题）
    priority_list.sort(key=lambda x: len(x[0]), reverse=True)
    
    # 顺序替换
    for src_term, tgt_term, term_type in priority_list:
        if src_term not in protected:
            continue
        
        ph = f"__PH{ph_index}__"
        
        if src == "en":
            # 英文：使用单词边界正则表达式
            pattern = r'\b' + re.escape(src_term) + r'\b'
            if re.search(pattern, protected, re.IGNORECASE):
                protected = re.sub(pattern, ph, protected, flags=re.IGNORECASE)
                restore.append((ph, tgt_term))
                ph_index += 1
        else:
            # 中文：直接替换（中文没有单词边界）
            protected = protected.replace(src_term, ph)
            restore.append((ph, tgt_term))
            ph_index += 1
    
    return protected, restore


def _restore_one(text: str, restore_pairs: List[Tuple[str, str]]) -> str:
    """恢复保护的术语"""
    out = text
    for ph, real in restore_pairs:
        out = out.replace(ph, real)
    # 清理额外空格
    out = re.sub(r'[ \t]+', ' ', out)
    return out.strip()


# ============ PATCH 3: 异常处理和日志 ============

def translate_text_block_robust(base_translate, src: str, tgt: str, text: str) -> str:
    """
    带异常处理和降级的翻译函数
    
    策略：
    1. 保护术语
    2. 分句翻译
    3. 恢复术语
    4. 异常时返回原文
    """
    if not text or not text.strip():
        return text
    
    try:
        # 第1步：保护术语
        protected, restore_pairs = _protect_one_improved(text, src, tgt)
        
        # 第2步：分句
        parts = sent_split(protected)
        if not parts:
            return _restore_one(protected, restore_pairs)
        
        # 第3步：翻译（带异常处理）
        try:
            outs = base_translate(parts)
            logger.debug(f"成功翻译 {len(parts)} 个句子")
        except Exception as e:
            logger.warning(f"翻译批次失败 ({e})，使用原文进行降级处理")
            outs = parts  # 降级：使用原文
        
        # 第4步：合并
        joined = " ".join(outs)
        
        # 第5步：恢复术语
        result = _restore_one(joined, restore_pairs)
        
        return result
    
    except Exception as e:
        logger.error(f"文本块处理失败: {text[:50]}... ({e})")
        return text  # 最后的降级处理


# ============ PATCH 1: 格式保留 ============

def write_textframe_preserved(tf, new_text: str, old_text: str = None):
    """
    保留格式的文本框写入
    
    特性：
    - 保留字体名称
    - 保留字体大小
    - 保留颜色
    - 保留加粗/斜体
    - 保留段落对齐
    - 保留缩进级别
    """
    if not new_text or not new_text.strip():
        return
    
    try:
        # 步骤1：提取原始段落的格式信息
        original_paras = list(tf.paragraphs)
        
        original_font_size = None
        original_font_name = None
        original_bold = False
        original_italic = False
        original_color = None
        original_alignment = None
        original_level = 0
        
        if original_paras and original_paras[0].runs:
            first_run = original_paras[0].runs[0]
            original_font_size = first_run.font.size
            original_font_name = first_run.font.name
            original_bold = first_run.font.bold if first_run.font.bold is not None else False
            original_italic = first_run.font.italic if first_run.font.italic is not None else False
            
            if first_run.font.color and hasattr(first_run.font.color, 'rgb') and first_run.font.color.rgb:
                original_color = first_run.font.color.rgb
            
            original_alignment = original_paras[0].alignment
            original_level = original_paras[0].level if hasattr(original_paras[0], 'level') else 0
        
        # 步骤2：清空文本框
        tf.clear()
        
        # 步骤3：按换行符分割文本
        lines = new_text.split('\n')
        
        # 步骤4：添加第一行（复用第一段落，保留格式）
        first_para = tf.paragraphs[0]
        
        if original_alignment is not None:
            try:
                first_para.alignment = original_alignment
            except Exception as e:
                logger.debug(f"无法应用段落对齐: {e}")
        
        first_run = first_para.add_run(lines[0] if lines else "")
        
        # 应用原始格式到第一行
        if original_font_name:
            try:
                first_run.font.name = original_font_name
            except Exception as e:
                logger.debug(f"无法应用字体名称 {original_font_name}: {e}")
        
        if original_font_size:
            try:
                first_run.font.size = original_font_size
            except Exception as e:
                logger.debug(f"无法应用字体大小: {e}")
        
        try:
            first_run.font.bold = original_bold
            first_run.font.italic = original_italic
        except Exception as e:
            logger.debug(f"无法应用字体样式: {e}")
        
        if original_color:
            try:
                first_run.font.color.rgb = original_color
            except Exception as e:
                logger.debug(f"无法应用颜色: {e}")
        
        # 步骤5：添加后续行
        for line_text in lines[1:]:
            new_para = tf.add_paragraph()
            
            # 保留相同的缩进级别
            try:
                new_para.level = original_level
            except Exception as e:
                logger.debug(f"无法应用缩进级别: {e}")
            
            # 添加文本
            run = new_para.add_run(line_text)
            
            # 继承格式
            if original_font_name:
                try:
                    run.font.name = original_font_name
                except:
                    pass
            
            if original_font_size:
                try:
                    run.font.size = original_font_size
                except:
                    pass
            
            try:
                run.font.bold = original_bold
                run.font.italic = original_italic
            except:
                pass
            
            if original_color:
                try:
                    run.font.color.rgb = original_color
                except:
                    pass
        
        logger.debug(f"格式保留成功: {new_text[:50]}...")
    
    except Exception as e:
        logger.warning(f"格式保留失败: {e}，使用纯文本模式")
        try:
            tf.clear()
            tf.paragraphs[0].text = new_text
        except Exception as e2:
            logger.error(f"纯文本写入也失败: {e2}")


# ============ PPT文本处理 ============

def iter_text_frames(shape):
    """递归迭代所有文本框（支持组和表格）"""
    if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
        for s in shape.shapes:
            yield from iter_text_frames(s)
    elif shape.shape_type == MSO_SHAPE_TYPE.TABLE and hasattr(shape, "table"):
        for r in shape.table.rows:
            for c in r.cells:
                if c.text_frame:
                    yield c.text_frame
    else:
        if getattr(shape, "has_text_frame", False) and shape.has_text_frame:
            yield shape.text_frame


def collect_text_frames(prs: Presentation) -> List[Tuple]:
    """提取所有文本框及其内容"""
    frames = []
    for slide_idx, slide in enumerate(prs.slides):
        for shape_idx, shp in enumerate(slide.shapes):
            for tf in iter_text_frames(shp):
                txt = "\n".join([p.text for p in tf.paragraphs]).strip()
                if txt:
                    frames.append((tf, txt, slide_idx, shape_idx))
    return frames


# ============ 翻译器构建 ============

def build_translator(engine: str, src: str, tgt: str):
    """构建翻译管道"""
    if engine == "opus":
        model_name = f"Helsinki-NLP/opus-mt-{src}-{tgt}"
        logger.info(f"加载 Opus MT 模型: {model_name}")
        tok = AutoTokenizer.from_pretrained(model_name)
        mdl = AutoModelForSeq2SeqLM.from_pretrained(model_name)
        pl = pipeline("translation", model=mdl, tokenizer=tok)
        return lambda texts: [o["translation_text"] for o in pl(texts)]
    
    elif engine == "nllb":
        model_name = "facebook/nllb-200-distilled-600M"
        logger.info(f"加载 NLLB-200 模型: {model_name}")
        tok = AutoTokenizer.from_pretrained(model_name)
        mdl = AutoModelForSeq2SeqLM.from_pretrained(model_name)
        src_map = {"zh":"zho_Hans","en":"eng_Latn"}
        tgt_map = {"zh":"zho_Hans","en":"eng_Latn"}
        pl = pipeline("translation", model=mdl, tokenizer=tok,
                      src_lang=src_map[src], tgt_lang=tgt_map[tgt], max_length=1024)
        return lambda texts: [o["translation_text"] for o in pl(texts)]
    
    elif engine == "m2m100":
        model_name = "facebook/m2m100_418M"
        logger.info(f"加载 M2M100 模型: {model_name}")
        tok = AutoTokenizer.from_pretrained(model_name)
        mdl = AutoModelForSeq2SeqLM.from_pretrained(model_name)
        def _translate(texts):
            tok.src_lang = {"zh":"zh","en":"en"}[src]
            inputs = tok(texts, return_tensors="pt", padding=True, truncation=True, max_length=800)
            gen = mdl.generate(**inputs, forced_bos_token_id=tok.get_lang_id({"zh":"zh","en":"en"}[tgt]), max_length=1024)
            return [tok.decode(g, skip_special_tokens=True) for g in gen]
        return _translate
    
    else:
        raise ValueError(f"Unknown engine: {engine}")


# ============ PATCH 4: 改进OCR处理 ============

def process_pictures_with_ocr_improved(prs: Presentation, translate_one, 
                                       min_conf=0.5, overlay_opacity=200, 
                                       ocr_langs=None):
    """
    改进的OCR处理 - 过滤低置信度和短文本
    
    优化点：
    - 过滤低置信度结果
    - 过滤过短文本（单字符等噪音）
    - 异常处理和恢复
    - 详细日志
    """
    if ocr_langs is None:
        ocr_langs = ['ch_sim', 'en']
    
    logger.info(f"初始化 OCR Reader，语言: {ocr_langs}")
    reader = easyocr.Reader(ocr_langs, gpu=False, verbose=False)
    
    processed_count = 0
    total_regions = 0
    skipped_regions = 0
    
    for slide_idx, slide in enumerate(prs.slides):
        for shape_idx, shape in enumerate(slide.shapes):
            if shape.shape_type != MSO_SHAPE_TYPE.PICTURE:
                continue
            
            try:
                img_bytes = shape.image.blob
                img = Image.open(BytesIO(img_bytes)).convert("RGB")
                arr = np.array(img)
                
                logger.debug(f"处理图片: Slide {slide_idx}, Shape {shape_idx}, 大小: {arr.shape}")
                
                # 获取原始OCR结果
                raw_results = reader.readtext(arr, detail=1)
                total_regions += len(raw_results)
                
                # ✓ PATCH 4 优化1: 过滤低置信度和过短的文本
                filtered_results = []
                for bbox, txt, conf in raw_results:
                    txt_stripped = txt.strip()
                    
                    # 过滤条件
                    if conf < min_conf:
                        skipped_regions += 1
                        logger.debug(f"跳过低置信度结果 (conf={conf:.2f}): {txt_stripped[:20]}")
                        continue
                    
                    if len(txt_stripped) < 2:
                        skipped_regions += 1
                        logger.debug(f"跳过过短文本: '{txt_stripped}'")
                        continue
                    
                    filtered_results.append((bbox, txt_stripped, conf))
                
                if not filtered_results:
                    logger.debug(f"Slide {slide_idx}: 没有有效的OCR结果")
                    continue
                
                logger.info(f"Slide {slide_idx}: OCR检测到 {len(filtered_results)} 个文本区域 "
                          f"(过滤了 {len(raw_results) - len(filtered_results)} 个)")
                
                # ✓ PATCH 4 优化2: 翻译并绘制
                img_out = pil_draw_translated_improved(
                    img, filtered_results, translate_one, 
                    min_conf=min_conf, overlay_opacity=overlay_opacity
                )
                
                # 替换图片
                buf = BytesIO()
                ext = (shape.image.ext or "png").lower()
                fmt = "PNG" if ext in ("png", "gif", "bmp") else "JPEG"
                img_out.save(buf, format=fmt)
                
                blip = shape._element.blipFill.blip
                rId = blip.rEmbed
                image_part = shape.part.related_part(rId)
                if hasattr(image_part, "blob"):
                    image_part.blob = buf.getvalue()
                else:
                    image_part._blob = buf.getvalue()
                
                processed_count += 1
            
            except Exception as e:
                logger.warning(f"Slide {slide_idx}, Shape {shape_idx} OCR处理失败: {e}")
                continue
    
    logger.info(f"OCR处理完毕: 处理了 {processed_count} 张图片, "
              f"总区域 {total_regions}, 过滤 {skipped_regions} 个")


def pil_draw_translated_improved(img: Image.Image, ocr_results, translate_one, 
                                 min_conf=0.5, overlay_opacity=200) -> Image.Image:
    """改进的图片翻译绘制"""
    if not ocr_results:
        return img
    
    # 翻译所有文本
    translated = []
    for bbox, txt, conf in ocr_results:
        try:
            trans = translate_one(txt)
            translated.append(trans)
            logger.debug(f"翻译: '{txt}' -> '{trans}'")
        except Exception as e:
            logger.warning(f"翻译失败，使用原文: {txt} ({e})")
            translated.append(txt)
    
    img = img.convert("RGBA")
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    # 自动字体大小计算
    base_size = max(12, min(16, img.size[0] // 120))
    try:
        font = ImageFont.truetype("arial.ttf", size=base_size)
    except:
        font = ImageFont.load_default()
    
    for (bbox, txt, conf), trans in zip(ocr_results, translated):
        xs = [int(p[0]) for p in bbox]
        ys = [int(p[1]) for p in bbox]
        x1, y1, x3, y3 = min(xs), min(ys), max(xs), max(ys)
        
        pad = max(2, int(0.02 * (x3 - x1 + y3 - y1)))
        rect = [x1 - pad, y1 - pad, x3 + pad, y3 + pad]
        
        # 绘制背景
        draw.rectangle(rect, fill=(255, 255, 255, overlay_opacity))
        
        # 绘制文本
        try:
            draw.text((rect[0] + 2, rect[1] + 2), trans, 
                     fill=(0, 0, 0, 255), font=font)
        except UnicodeEncodeError:
            # 降级处理
            safe_trans = ''.join(ch if ord(ch) < 256 else '?' for ch in trans)
            draw.text((rect[0] + 2, rect[1] + 2), safe_trans,
                     fill=(0, 0, 0, 255), font=ImageFont.load_default())
    
    return Image.alpha_composite(img, overlay).convert("RGB")


# ============ 主程序 ============

def main():
    ap = argparse.ArgumentParser(
        description="PPT 中英文翻译工具 - 优化版本"
    )
    ap.add_argument("--input", required=True, help="输入PPT文件")
    ap.add_argument("--out", default=None, help="输出PPT文件")
    ap.add_argument("--src", choices=["zh","en"], required=True, help="源语言")
    ap.add_argument("--tgt", choices=["zh","en"], required=True, help="目标语言")
    ap.add_argument("--engine", choices=["opus","nllb","m2m100"], default="opus", help="翻译引擎")
    ap.add_argument("--batch", type=int, default=16, help="批处理大小")
    ap.add_argument("--ocr", type=str, default="True", help="是否启用OCR")
    ap.add_argument("--ocr_min_conf", type=float, default=0.5, help="OCR最小置信度")
    ap.add_argument("--overlay_opacity", type=int, default=200, help="OCR覆盖层透明度")
    ap.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING"], default="INFO", help="日志级别")
    
    args = ap.parse_args()
    
    # 设置日志级别
    logger.setLevel(getattr(logging, args.log_level))
    
    logger.info("=" * 60)
    logger.info("PPT 翻译脚本 - 优化版本启动")
    logger.info("=" * 60)
    logger.info(f"输入文件: {args.input}")
    logger.info(f"语言对: {args.src} -> {args.tgt}")
    logger.info(f"翻译引擎: {args.engine}")
    logger.info(f"启用 OCR: {args.ocr.lower() in ('true','1','yes','y')}")
    
    # 设置输出路径
    inp = Path(args.input)
    outp = Path(args.out) if args.out else inp.with_name(f"{inp.stem}_{args.tgt}.pptx")
    
    logger.info(f"输出文件: {outp}")
    
    try:
        # 构建翻译器
        logger.info("构建翻译器...")
        base_translator = build_translator(args.engine, args.src, args.tgt)
        
        # 定义翻译函数（应用所有补丁）
        def translate_one(s: str) -> str:
            return translate_text_block_robust(base_translator, args.src, args.tgt, s)
        
        # 加载PPT
        logger.info(f"加载PPT文件...")
        prs = Presentation(str(inp))
        logger.info(f"PPT包含 {len(prs.slides)} 个幻灯片")
        
        # 第1步：翻译文本框
        logger.info("第1步: 翻译文本框...")
        frames = collect_text_frames(prs)
        logger.info(f"找到 {len(frames)} 个文本框")
        
        if frames:
            # 去重
            uniq = list({txt for _, txt, _, _ in frames})
            logger.info(f"包含 {len(uniq)} 个唯一文本")
            
            # 翻译
            trans_map = {}
            for i in range(0, len(uniq), args.batch):
                batch = uniq[i:i+args.batch]
                try:
                    outs = [translate_one(t) for t in batch]
                    for k, v in zip(batch, outs):
                        trans_map[k] = v
                    logger.info(f"已翻译 {min(i+len(batch), len(uniq))}/{len(uniq)} 个文本块")
                except Exception as e:
                    logger.error(f"批处理失败 (第 {i}-{i+len(batch)} 个): {e}")
                    for t in batch:
                        trans_map[t] = t  # 降级处理
            
            # 写入翻译结果（应用PATCH 1）
            for tf, txt, slide_idx, shape_idx in frames:
                try:
                    write_textframe_preserved(tf, trans_map.get(txt, txt), txt)
                except Exception as e:
                    logger.warning(f"Slide {slide_idx} Shape {shape_idx}: 写入失败 {e}")
        
        # 第2步：OCR
        if args.ocr.lower() in ("true","1","yes","y"):
            logger.info("第2步: 处理图片OCR...")
            ocr_langs = ['ch_sim','en'] if args.src=='zh' else ['en','ch_sim']
            process_pictures_with_ocr_improved(
                prs,
                translate_one=translate_one,
                min_conf=args.ocr_min_conf,
                overlay_opacity=args.overlay_opacity,
                ocr_langs=ocr_langs
            )
        
        # 保存
        logger.info("保存PPT文件...")
        outp.parent.mkdir(parents=True, exist_ok=True)
        prs.save(str(outp))
        logger.info(f"✓ 完成！文件已保存到: {outp}")
        
        # 生成审计日志
        audit_data = {
            "timestamp": datetime.now().isoformat(),
            "input": str(inp),
            "output": str(outp),
            "language_pair": f"{args.src}->{args.tgt}",
            "engine": args.engine,
            "text_frames_processed": len(frames),
            "ocr_enabled": args.ocr.lower() in ("true","1","yes","y"),
        }
        
        audit_file = outp.with_stem(f"{outp.stem}_audit").with_suffix(".json")
        with open(audit_file, 'w', encoding='utf-8') as f:
            json.dump(audit_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"审计日志已保存到: {audit_file}")
        logger.info("=" * 60)
    
    except Exception as e:
        logger.error(f"✗ 处理失败: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    main()
