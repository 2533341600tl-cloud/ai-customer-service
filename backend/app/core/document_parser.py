"""
文档解析器
支持 .txt / .md / .pdf 格式的文档解析与分块
"""
import logging
import re
from pathlib import Path
from typing import List, Tuple

logger = logging.getLogger(__name__)

# 分块配置
CHUNK_SIZE = 500      # 每块最大字符数
CHUNK_OVERLAP = 80    # 块间重叠字符数


def parse_document(file_path: str) -> str:
    """
    解析文档，返回纯文本内容
    支持: .txt, .md, .pdf
    """
    ext = Path(file_path).suffix.lower()

    if ext == ".txt":
        return _parse_txt(file_path)
    elif ext == ".md":
        return _parse_md(file_path)
    elif ext == ".pdf":
        return _parse_pdf(file_path)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def _parse_txt(file_path: str) -> str:
    """解析纯文本文件"""
    return _read_text_file(file_path)


def _parse_md(file_path: str) -> str:
    """
    解析 Markdown 文件
    保留标题结构，去除格式标记
    """
    content = _read_text_file(file_path)

    # 简单清洗：保留标题标记用于语义分割
    # 去除图片链接
    content = re.sub(r'!\[.*?\]\(.*?\)', '', content)
    # 去除 HTML 标签
    content = re.sub(r'<[^>]+>', '', content)
    return content


def _read_text_file(file_path: str) -> str:
    """读取文本文件，兼容 UTF-8 BOM 和常见中文编码"""
    last_error = None
    for encoding in ("utf-8-sig", "utf-8", "gbk"):
        try:
            with open(file_path, "r", encoding=encoding) as f:
                return f.read()
        except UnicodeDecodeError as e:
            last_error = e
    raise last_error


def _parse_pdf(file_path: str) -> str:
    """解析 PDF 文件（使用 PyMuPDF）"""
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(file_path)
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        return text
    except ImportError:
        raise ImportError("pymupdf is required for PDF parsing. Install: pip install pymupdf")


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[Tuple[str, dict]]:
    """
    文本分块，返回 (chunk_text, chunk_metadata) 列表

    分块策略：
    1. 优先按段落（双换行）分割
    2. 如果段落过长，按句子分割
    3. 如果句子仍过长，按固定长度截断
    4. 块间保留 overlap 的重叠文本
    """
    # 第一步：按段落分割
    paragraphs = re.split(r'\n\s*\n', text)
    paragraphs = [p.strip() for p in paragraphs if p.strip()]

    chunks_with_meta = []
    current_chunk = ""
    current_start = 0  # 在原文本中的起始位置（近似）

    for para in paragraphs:
        if is_markdown_header(para):
            # 标题作为独立块或与前块合并
            if current_chunk:
                chunks_with_meta.append((current_chunk.strip(), {"start": current_start, "size": len(current_chunk)}))
                current_chunk = ""
            current_chunk = para + "\n"
            continue

        # 如果当前块 + 新段落不超过 chunk_size，合并
        if len(current_chunk) + len(para) <= chunk_size:
            current_chunk += para + "\n\n"
        else:
            # 保存当前块
            if current_chunk.strip():
                chunks_with_meta.append((current_chunk.strip(), {"start": current_start, "size": len(current_chunk)}))
                current_start += len(current_chunk)

            # 处理过长的段落
            if len(para) > chunk_size:
                sub_chunks = _split_long_paragraph(para, chunk_size, overlap)
                for sub in sub_chunks:
                    chunks_with_meta.append((sub, {"start": current_start, "size": len(sub)}))
                    current_start += len(sub) - overlap
                current_chunk = ""
            else:
                current_chunk = para + "\n\n"

    # 保存最后一个块
    if current_chunk.strip():
        chunks_with_meta.append((current_chunk.strip(), {"start": current_start, "size": len(current_chunk)}))

    # 添加重叠
    chunks_with_overlap = _add_overlap(chunks_with_meta, overlap)

    # 过滤太短的块
    chunks_with_overlap = [(c, m) for c, m in chunks_with_overlap if len(c.strip()) >= 20]

    logger.info(f"Text chunked into {len(chunks_with_overlap)} chunks (size={chunk_size}, overlap={overlap})")
    return chunks_with_overlap


def _split_long_paragraph(text: str, chunk_size: int, overlap: int) -> List[str]:
    """将超长段落按句子+固定长度分割"""
    sentences = re.split(r'(?<=[。！？.!?])\s*', text)
    chunks = []
    current = ""

    for sent in sentences:
        if len(current) + len(sent) <= chunk_size:
            current += sent
        else:
            if current.strip():
                chunks.append(current.strip())
            # 如果单句仍然超长，强制截断
            if len(sent) > chunk_size:
                for i in range(0, len(sent), chunk_size - overlap):
                    chunks.append(sent[i:i + chunk_size])
            else:
                current = sent

    if current.strip():
        chunks.append(current.strip())

    return chunks


def _add_overlap(chunks_with_meta: List[Tuple[str, dict]], overlap: int) -> List[Tuple[str, dict]]:
    """为分块添加前后重叠"""
    result = []
    for i, (chunk, meta) in enumerate(chunks_with_meta):
        prev_text = chunks_with_meta[i-1][0][-overlap:] if i > 0 else ""
        next_text = chunks_with_meta[i+1][0][:overlap] if i < len(chunks_with_meta)-1 else ""
        enhanced = prev_text + chunk + next_text
        result.append((enhanced, meta))
    return result


def is_markdown_header(line: str) -> bool:
    """判断是否为 Markdown 标题行"""
    return bool(re.match(r'^#{1,6}\s', line.strip()))


def estimate_chunk_count(text: str) -> int:
    """估算分块数量"""
    return max(1, len(text) // (CHUNK_SIZE - CHUNK_OVERLAP))
