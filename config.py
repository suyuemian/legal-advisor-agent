"""
法律顾问智能体 — 配置管理
集中管理 API Key、模型参数、路径常量、法律领域配置
"""
import os
import ssl

# ---- 自动加载 .env 文件 ----
try:
    from dotenv import load_dotenv
    _env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(_env_path):
        load_dotenv(_env_path)
except ImportError:
    pass  # python-dotenv 可选依赖

# ==================== 路径配置 ====================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KNOWLEDGE_DIR = os.path.join(BASE_DIR, "knowledge")
LAWS_DIR = os.path.join(KNOWLEDGE_DIR, "laws")
INDEXES_DIR = os.path.join(KNOWLEDGE_DIR, "indexes")

# ==================== LLM API 配置（兼容任意 OpenAI 接口） ====================
# 通用配置：换了模型只需改这三个变量，不需要改代码
#   示例（DeepSeek）:   LLM_BASE_URL=https://api.deepseek.com/v1    LLM_MODEL=deepseek-chat
#   示例（OpenAI）:     LLM_BASE_URL=https://api.openai.com/v1       LLM_MODEL=gpt-4o
#   示例（本地 vLLM）:  LLM_BASE_URL=http://localhost:8000/v1        LLM_MODEL=qwen2.5-7b
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "")
LLM_MODEL = os.getenv("LLM_MODEL", "")

# DeepSeek 专用配置（向后兼容：LLM_* 为空时自动 fallback）
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
DEEPSEEK_MODEL = "deepseek-v4-pro"

# 最终取值（通用优先 → DeepSeek fallback）
API_KEY = LLM_API_KEY or DEEPSEEK_API_KEY
BASE_URL = LLM_BASE_URL or DEEPSEEK_BASE_URL
MODEL = LLM_MODEL or DEEPSEEK_MODEL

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


# ==================== 启动校验 ====================

def _validate_config():
    """校验必需的配置项是否存在"""
    if not API_KEY:
        raise RuntimeError(
            "\n❌ API Key 未设置！\n"
            "请通过以下方式之一设置：\n"
            "  1. 通用变量（推荐）: LLM_API_KEY=sk-your-key\n"
            "  2. DeepSeek 变量:     DEEPSEEK_API_KEY=sk-your-key\n"
            "  3. .env 文件:         复制 .env.example → .env，填入你的 Key\n"
        )


_validate_config()
