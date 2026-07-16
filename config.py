"""
法律顾问智能体 — 配置管理
集中管理 API Key、模型参数、路径常量、法律领域配置
"""
import os
import ssl

# ==================== 路径配置 ====================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KNOWLEDGE_DIR = os.path.join(BASE_DIR, "knowledge")
LAWS_DIR = os.path.join(KNOWLEDGE_DIR, "laws")
INDEXES_DIR = os.path.join(KNOWLEDGE_DIR, "indexes")

# ==================== DeepSeek API 配置 ====================
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
DEEPSEEK_MODEL = "deepseek-chat"

# ==================== 模型参数 ====================
LLM_TEMPERATURE = 0.3
LLM_MAX_TOKENS = 2048
RETRIEVAL_TOP_K = 5

# ==================== Embedding 模型 ====================
EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
EMBEDDING_DEVICE = "cpu"

# ==================== 法律领域配置 ====================
# domain → (law_name, index_filename, description)
DOMAIN_CONFIG = {
    "civil": {
        "law_name": "中华人民共和国民法典",
        "index_name": "civil",
        "description": "民法领域（婚姻、继承、合同、物权、侵权责任等）",
        "txt_file": "民法典.txt",
    },
    "criminal": {
        "law_name": "中华人民共和国刑法",
        "index_name": "criminal",
        "description": "刑法领域（犯罪、刑罚、刑事责任等）",
        "txt_file": "刑法.txt",
    },
    "labor": {
        "law_name": "中华人民共和国劳动法",
        "index_name": "labor",
        "description": "劳动法领域（劳动合同、工资、工伤、社保等）",
        "txt_file": "劳动法.txt",
    },
    "corporate": {
        "law_name": "中华人民共和国公司法",
        "index_name": "corporate",
        "description": "公司法领域（公司设立、股权、破产等）",
        "txt_file": "公司法.txt",
    },
    "administrative": {
        "law_name": "中华人民共和国行政处罚法",
        "index_name": "administrative",
        "description": "行政法领域（行政处罚、行政复议等）",
        "txt_file": "行政处罚法.txt",
    },
    "other": {
        "law_name": "综合法律检索",
        "index_name": None,
        "description": "其他或无法判断的法律问题",
        "txt_file": None,
    },
}

# ==================== 网络配置 ====================
def setup_network():
    """配置网络环境（镜像 + SSL + 离线模式）"""
    os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
    os.environ.setdefault("HUGGINGFACE_HUB_DISABLE_TELEMETRY", "1")
    # 禁用 SSL 验证以解决某些网络环境下的证书问题
    ssl._create_default_https_context = ssl._create_unverified_context
    # 优先使用本地缓存，避免每次启动都发网络请求校验
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
