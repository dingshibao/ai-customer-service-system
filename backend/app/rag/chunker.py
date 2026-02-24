"""
按 docs/rag_knowledge/README.md 的切块策略对 Markdown 进行切分。
原则：以 ##、### 为边界；不拆表、不拆问答对；带上级标题上下文；FAQ 可 2–3 组合并。
"""
import re
from pathlib import Path
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class ChunkResult:
    """单个 chunk 及元数据，用于写入向量库。"""
    content: str
    source: str
    section: str
    domain: str


# 每个业务域对应的目录名（与 docs/rag_knowledge 下一致）
DOMAIN_BY_DIR = {
    "product": "product",
    "policy": "policy",
    "process_faq": "process_faq",
    "logistics": "logistics",
}

# 单 chunk 建议最大字符数，超过则按段落再拆（不拆表、不拆问答）
MAX_CHUNK_CHARS = 600

# FAQ 类小节中每块包含的 Q&A 数量
FAQ_GROUP_SIZE = 3


def _split_long_chunk(content: str, section_label: str) -> List[str]:
    """
    对过长内容按段落拆分，不拆表格（连续 | 行）、不拆单个 Q&A 对。
    返回多段 content，每段带 section_label 前缀。
    """
    if len(content.strip()) <= MAX_CHUNK_CHARS:
        return [content] if content.strip() else []

    lines = content.split("\n")
    paragraphs: List[List[str]] = []
    current: List[str] = []
    in_table = False
    in_qa = False

    for i, line in enumerate(lines):
        is_table_line = line.strip().startswith("|")
        is_qa_start = bool(re.match(r"^###\s*Q\d+", line.strip()))

        if is_table_line:
            if not in_table and current:
                paragraphs.append(current)
                current = []
            in_table = True
            current.append(line)
        elif in_table:
            in_table = False
            if current:
                paragraphs.append(current)
                current = []
            if is_qa_start:
                in_qa = True
            current.append(line)
        elif is_qa_start:
            if current and not in_qa:
                paragraphs.append(current)
                current = []
            in_qa = True
            current.append(line)
        elif in_qa and (line.strip().startswith("可") or line.strip().startswith("不") or "：" in line[:20]):
            current.append(line)
        elif line.strip() == "":
            if current and not in_table:
                # 段落边界
                block = "\n".join(current)
                if len(block) >= MAX_CHUNK_CHARS and not in_qa:
                    paragraphs.append(current)
                    current = []
                elif current and not any(l.strip().startswith("|") for l in current):
                    paragraphs.append(current)
                    current = []
            elif current:
                current.append(line)
        else:
            if in_qa:
                in_qa = False
                if current:
                    paragraphs.append(current)
                    current = []
            current.append(line)

    if current:
        paragraphs.append(current)

    result = []
    for p in paragraphs:
        text = "\n".join(p).strip()
        if text:
            result.append(f"{section_label}\n\n{text}")
    return result if result else [content]


def chunk_markdown_file(
    file_path: Path,
    base_dir: Path,
    domain: str,
    faq_group_size: int = FAQ_GROUP_SIZE,
    max_chunk_chars: int = MAX_CHUNK_CHARS,
) -> List[ChunkResult]:
    """
    对单个 Markdown 文件按 ## / ### 切块，带 source、section、domain 元数据。

    :param file_path: 文件绝对或相对路径。
    :param base_dir: 知识库根目录（用于计算 source 相对路径）。
    :param domain: 业务域，如 product / policy / process_faq / logistics。
    :param faq_group_size: FAQ 小节中每块合并的 Q&A 数量。
    :param max_chunk_chars: 单块最大字符数，超过则按段落再拆。
    :return: ChunkResult 列表。
    """
    text = file_path.read_text(encoding="utf-8")
    try:
        source = file_path.relative_to(base_dir).as_posix()
    except ValueError:
        source = file_path.name

    # 按 ## 拆成若干大节
    major_blocks = re.split(r"\n(?=##\s+)", text.strip())
    if not major_blocks:
        return []

    chunks_out: List[ChunkResult] = []
    for block in major_blocks:
        if not block.strip():
            continue
        lines = block.split("\n")
        if not lines:
            continue
        # 第一节可能没有 ## 开头（文档开头到第一个 ##）
        if lines[0].startswith("## "):
            section_title = lines[0].replace("##", "").strip()
            body_lines = lines[1:]
        else:
            section_title = "一、文档说明"
            body_lines = lines

        body = "\n".join(body_lines).strip()
        if not body:
            continue

        # 按 ### 拆成子节
        sub_blocks = re.split(r"\n(?=###\s+)", body)
        is_faq_section = "FAQ" in section_title or "常见问题" in section_title or "常见问题" in section_title

        sub_chunks: List[tuple[str, str]] = []  # (subsection_title, content)
        for sub in sub_blocks:
            if not sub.strip():
                continue
            sub_lines = sub.split("\n")
            if sub_lines[0].startswith("### "):
                sub_title = sub_lines[0].replace("###", "").strip()
                sub_content = "\n".join(sub_lines[1:]).strip()
            else:
                sub_title = section_title
                sub_content = sub.strip()
            if sub_content:
                sub_chunks.append((sub_title, sub_content))

        if not sub_chunks:
            # 整节没有 ###，整节一块
            section_label = f"## {section_title}"
            if len(body) > max_chunk_chars:
                for part in _split_long_chunk(body, section_label):
                    chunks_out.append(ChunkResult(
                        content=part,
                        source=source,
                        section=section_title,
                        domain=domain,
                    ))
            else:
                chunks_out.append(ChunkResult(
                    content=f"## {section_title}\n\n{body}",
                    source=source,
                    section=section_title,
                    domain=domain,
                ))
            continue

        # FAQ 类：每 faq_group_size 个子块合并为一块
        if is_faq_section and faq_group_size > 1:
            for i in range(0, len(sub_chunks), faq_group_size):
                group = sub_chunks[i : i + faq_group_size]
                combined = "\n\n".join(
                    f"### {t}\n\n{c}" for t, c in group
                )
                section_label = f"## {section_title}"
                if len(combined) > max_chunk_chars:
                    for part in _split_long_chunk(combined, section_label):
                        chunks_out.append(ChunkResult(
                            content=part,
                            source=source,
                            section=section_title,
                            domain=domain,
                        ))
                else:
                    chunks_out.append(ChunkResult(
                        content=f"## {section_title}\n\n{combined}",
                        source=source,
                        section=section_title,
                        domain=domain,
                    ))
        else:
            for sub_title, sub_content in sub_chunks:
                section_label = f"## {section_title}\n\n### {sub_title}"
                if len(sub_content) > max_chunk_chars:
                    for part in _split_long_chunk(sub_content, section_label):
                        chunks_out.append(ChunkResult(
                            content=part,
                            source=source,
                            section=f"{section_title} > {sub_title}",
                            domain=domain,
                        ))
                else:
                    chunks_out.append(ChunkResult(
                        content=f"## {section_title}\n\n### {sub_title}\n\n{sub_content}",
                        source=source,
                        section=f"{section_title} > {sub_title}",
                        domain=domain,
                    ))

    return chunks_out


def collect_markdown_files(knowledge_root: Path) -> List[tuple[Path, str]]:
    """
    扫描 knowledge_root 下各业务域目录中的 .md 文件（排除 README），
    返回 [(path, domain), ...]。
    """
    result: List[tuple[Path, str]] = []
    for dir_name, domain in DOMAIN_BY_DIR.items():
        dir_path = knowledge_root / dir_name
        if not dir_path.is_dir():
            continue
        for f in dir_path.glob("*.md"):
            if f.name.upper() == "README.MD":
                continue
            result.append((f, domain))
    return result
