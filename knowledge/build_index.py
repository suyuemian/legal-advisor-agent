"""
构建多法律向量库脚本

用法：
    python build_index.py                    # 构建所有法律的 FAISS 索引
    python build_index.py --law civil        # 仅构建民法典索引

流程：
    1. 从 laws/ 目录读取法律 .txt 文件
    2. 按法条（"第X条"）分割文本
    3. 每条法条生成 embedding 并构建 FAISS 索引
    4. 保存索引到 indexes/ 目录
"""
import os
import sys
import ssl

# ⚠️ SSL 绕过和 HF 镜像必须在所有 ML 库导入之前设置
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
os.environ.setdefault("HUGGINGFACE_HUB_DISABLE_TELEMETRY", "1")
ssl._create_default_https_context = ssl._create_unverified_context

import argparse

# 确保能导入项目模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import (
    LAWS_DIR, INDEXES_DIR, DOMAIN_CONFIG,
    EMBEDDING_MODEL_NAME, EMBEDDING_DEVICE,
)
from agent.tools import split_by_article, extract_text_from_pdf

from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings


def build_index_for_law(domain: str, embeddings: HuggingFaceEmbeddings) -> bool:
    """
    为指定法律领域构建 FAISS 索引。

    Args:
        domain: 法律领域标识（如 civil, criminal）
        embeddings: 已初始化的嵌入模型

    Returns:
        是否成功构建
    """
    config = DOMAIN_CONFIG.get(domain)
    if not config or not config.get("index_name"):
        print(f"[跳过] 未知领域: {domain}")
        return False

    # 1. 读取法律文本
    txt_file = config.get("txt_file")
    if not txt_file:
        print(f"[跳过] {config['law_name']}: 未配置文本文件")
        return False

    txt_path = os.path.join(LAWS_DIR, txt_file)

    # 如果 txt 不存在，尝试从 PDF 转换
    if not os.path.exists(txt_path):
        pdf_file = txt_file.replace(".txt", ".pdf")
        pdf_path = os.path.join(LAWS_DIR, pdf_file)
        if os.path.exists(pdf_path):
            print(f"[转换] 从 PDF 提取文本: {pdf_file}")
            text = extract_text_from_pdf(pdf_path)
            os.makedirs(LAWS_DIR, exist_ok=True)
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"[保存] 文本已保存到: {txt_file}")
        else:
            print(f"[跳过] 文本文件不存在: {txt_file}（也未找到对应 PDF）")
            return False

    with open(txt_path, "r", encoding="utf-8") as f:
        text = f.read()

    print(f"[读取] {config['law_name']}: {len(text)} 字符")

    # 2. 按法条分割
    docs = split_by_article(text, config["law_name"])
    print(f"[分割] 共 {len(docs)} 条法条")

    if not docs:
        print(f"[警告] 未提取到任何法条，请检查文本格式")
        return False

    # 3. 构建 FAISS 索引
    index = FAISS.from_documents(docs, embeddings)

    # 4. 保存索引
    os.makedirs(INDEXES_DIR, exist_ok=True)
    index.save_local(
        folder_path=INDEXES_DIR,
        index_name=config["index_name"],
    )
    print(f"[完成] {config['law_name']} 索引已保存: {config['index_name']}.faiss/.pkl")
    return True


def main():
    parser = argparse.ArgumentParser(description="构建多法律向量库")
    parser.add_argument(
        "--law", type=str, default=None,
        help="指定要构建的法律领域（如 civil, criminal），不指定则构建全部"
    )
    parser.add_argument(
        "--list", action="store_true",
        help="列出所有可构建的法律领域"
    )
    args = parser.parse_args()

    if args.list:
        print("可构建的法律领域：")
        for domain, config in DOMAIN_CONFIG.items():
            if config.get("index_name"):
                print(f"  {domain}: {config['law_name']} ({config['txt_file']})")
        return

    # 初始化嵌入模型
    print(f"[初始化] 加载嵌入模型: {EMBEDDING_MODEL_NAME}")
    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL_NAME,
        model_kwargs={'device': EMBEDDING_DEVICE},
        encode_kwargs={'normalize_embeddings': True},
    )

    # 确定要构建的领域
    if args.law:
        domains = [args.law]
    else:
        domains = [d for d, c in DOMAIN_CONFIG.items() if c.get("index_name")]

    print(f"[开始] 将构建 {len(domains)} 个法律向量库: {domains}")

    success_count = 0
    for domain in domains:
        print(f"\n{'='*50}")
        if build_index_for_law(domain, embeddings):
            success_count += 1

    print(f"\n{'='*50}")
    print(f"[总结] 成功构建 {success_count}/{len(domains)} 个向量库")


if __name__ == "__main__":
    main()
