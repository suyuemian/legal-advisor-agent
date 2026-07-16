"""
法律检索工具函数
- 按法条分割文本（"第X条" 正则匹配）
- MultiLawRetriever：多法律向量库管理器
"""
import os
import re
import pickle
from typing import List, Dict, Optional

from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

from config import (
    INDEXES_DIR, DOMAIN_CONFIG, EMBEDDING_MODEL_NAME,
    EMBEDDING_DEVICE, RETRIEVAL_TOP_K,
)


# ==================== 按法条分割文本 ====================

def split_by_article(text: str, law_name: str) -> List[Document]:
    """
    按「第X条」分割法律文本，每条法条为一个 chunk。
    X 支持：阿拉伯数字（第123条）、中文数字（第一百二十三条）
    """
    pattern = r'(第[一二三四五六七八九十百千零\d]+条)'
    parts = re.split(pattern, text)

    documents = []
    # parts[0] 是第一个法条之前的文本（法律名称、目录等，通常可忽略或作为序言）
    for i in range(1, len(parts), 2):
        article_num = parts[i]
        article_content = parts[i + 1] if i + 1 < len(parts) else ""
        full_text = (article_num + article_content).strip()

        if len(full_text) < 10:  # 跳过过短的片段
            continue

        documents.append(Document(
            page_content=full_text,
            metadata={
                "law_name": law_name,
                "article": article_num,
            }
        ))

    return documents


# ==================== 多法律向量库检索器 ====================

class MultiLawRetriever:
    """
    管理多个 FAISS 索引的加载、检索。
    支持按领域路由检索——只检索指定领域的向量库。
    """

    def __init__(self):
        self._embeddings: Optional[HuggingFaceEmbeddings] = None
        self._indexes: Dict[str, FAISS] = {}  # domain → FAISS index

    @property
    def embeddings(self):
        if self._embeddings is None:
            self._embeddings = HuggingFaceEmbeddings(
                model_name=EMBEDDING_MODEL_NAME,
                model_kwargs={'device': EMBEDDING_DEVICE},
                encode_kwargs={'normalize_embeddings': True},
            )
        return self._embeddings

    def load_index(self, domain: str) -> Optional[FAISS]:
        """加载指定领域的 FAISS 索引"""
        if domain in self._indexes:
            return self._indexes[domain]

        config = DOMAIN_CONFIG.get(domain)
        if not config or not config["index_name"]:
            return None

        index_path = os.path.join(INDEXES_DIR, f"{config['index_name']}.faiss")
        pkl_path = os.path.join(INDEXES_DIR, f"{config['index_name']}.pkl")

        if not os.path.exists(index_path) or not os.path.exists(pkl_path):
            print(f"[警告] 索引文件不存在: {config['index_name']}，跳过加载")
            return None

        index = FAISS.load_local(
            folder_path=INDEXES_DIR,
            index_name=config["index_name"],
            embeddings=self.embeddings,
            allow_dangerous_deserialization=True,
        )
        self._indexes[domain] = index
        print(f"[索引] 已加载: {config['law_name']} ({domain})")
        return index

    def load_all_indexes(self) -> Dict[str, FAISS]:
        """加载所有可用的 FAISS 索引"""
        for domain in DOMAIN_CONFIG:
            self.load_index(domain)
        return self._indexes

    def get_available_domains(self) -> List[str]:
        """返回已加载的领域列表"""
        return list(self._indexes.keys())

    def retrieve(
        self,
        query: str,
        domain: str = "civil",
        k: int = RETRIEVAL_TOP_K,
    ) -> List[Document]:
        """
        在指定领域的向量库中检索相关法条。

        Args:
            query: 检索查询（可使用 keywords 辅助增强）
            domain: 法律领域
            k: 返回条数

        Returns:
            相关 Document 列表
        """
        index = self.load_index(domain)
        if index is None:
            # 回退：尝试在所有已加载的库中检索
            all_docs = []
            for d, idx in self._indexes.items():
                docs = idx.similarity_search(query, k=max(1, k // len(self._indexes)))
                all_docs.extend(docs)
            # 按相关度去重（简单策略：取前 k 条）
            return all_docs[:k]

        return index.similarity_search(query, k=k)

    def retrieve_with_keywords(
        self,
        query: str,
        keywords: List[str],
        domain: str = "civil",
        k: int = RETRIEVAL_TOP_K,
    ) -> List[Document]:
        """
        结合关键词增强检索：用 query + keywords 拼接检索。

        Args:
            query: 原始用户问题
            keywords: 意图识别提取的关键词
            domain: 法律领域
            k: 返回条数
        """
        # 将关键词拼接到查询中增强召回
        enhanced_query = query
        if keywords:
            enhanced_query = query + " " + " ".join(keywords)

        return self.retrieve(enhanced_query, domain=domain, k=k)


# ==================== 从 PDF 提取文本（复用现有逻辑）====================

def extract_text_from_pdf(pdf_path: str) -> str:
    """使用 pypdf 读取 PDF 文件，提取所有页面的文本"""
    from pypdf import PdfReader

    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF 文件未找到: {pdf_path}")

    reader = PdfReader(pdf_path)
    full_text = ""
    for page_num, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text()
        if page_text:
            full_text += page_text + "\n"
        else:
            print(f"警告：第 {page_num} 页无法提取文本，可能为扫描件。")
    return full_text


# ==================== 全局检索器实例 ====================

# 模块级单例，启动时初始化
retriever = MultiLawRetriever()
