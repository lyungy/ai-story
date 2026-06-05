"""配置管理模块"""
import yaml
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field


class ModelConfig(BaseModel):
    """模型配置"""
    id: str
    name: str
    reasoning: bool = False
    input: list[str] = ["text"]
    contextWindow: int = 128000
    maxTokens: int = 4096


class ProviderConfig(BaseModel):
    """Provider配置"""
    name: str
    provider: str = "openai"
    api_key: str
    base_url: str
    models: list[ModelConfig] = []


class LLMConfig(BaseModel):
    """LLM配置"""
    thinking_level: str = "medium"
    temperature: float = 0.7
    default_provider: Optional[str] = None
    default_model: Optional[str] = None
    providers: list[ProviderConfig] = []

    def get_provider(self, name: str) -> Optional[ProviderConfig]:
        """获取指定provider"""
        for p in self.providers:
            if p.name == name:
                return p
        return self.providers[0] if self.providers else None

    def get_model_info(self, provider_name: str, model_id: str) -> Optional[ModelConfig]:
        """获取模型信息"""
        provider = self.get_provider(provider_name)
        if not provider:
            return None
        for m in provider.models:
            if m.id == model_id:
                return m
        return provider.models[0] if provider.models else None


class StorageConfig(BaseModel):
    """存储配置"""
    data_dir: str = "./data"


class ServerConfig(BaseModel):
    """服务器配置"""
    host: str = "127.0.0.1"
    port: int = 8080
    debug: bool = True


class ClientConfig(BaseModel):
    """客户端配置"""
    port: int = 5174


class LoggingConfig(BaseModel):
    """日志配置"""
    level: str = "INFO"


class AppConfig(BaseModel):
    """应用配置"""
    llm: LLMConfig = Field(default_factory=LLMConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)
    server: ServerConfig = Field(default_factory=ServerConfig)
    client: ClientConfig = Field(default_factory=ClientConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)


def find_project_root() -> Path:
    """查找项目根目录（包含config.yaml的目录）"""
    current = Path(__file__).parent
    while current != current.parent:
        if (current / "config.yaml").exists():
            return current
        current = current.parent
    # 如果找不到，返回backend的父目录
    return Path(__file__).parent.parent.parent


def load_config(config_path: Optional[str] = None) -> AppConfig:
    """加载配置文件"""
    if config_path:
        path = Path(config_path)
    else:
        project_root = find_project_root()
        path = project_root / "config.yaml"
    
    if not path.exists():
        print(f"⚠️  配置文件不存在: {path}，使用默认配置")
        return AppConfig()
    
    with open(path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f) or {}
    
    return AppConfig(**data)


# 全局配置实例
config = load_config()

# 确保数据目录存在
data_dir = Path(config.storage.data_dir)
if not data_dir.is_absolute():
    data_dir = find_project_root() / data_dir
data_dir.mkdir(parents=True, exist_ok=True)
(data_dir / "projects").mkdir(exist_ok=True)
(data_dir / "templates").mkdir(exist_ok=True)
(data_dir / "logs").mkdir(exist_ok=True)
