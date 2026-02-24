"""
应用配置
"""
from pydantic_settings import BaseSettings
from typing import List
from dotenv import load_dotenv
import os
from pathlib import Path

load_dotenv()

class Settings(BaseSettings):
    
    PROJECT_NAME: str = "AI 智能客服系统"
    VERSION: str = "0.1.0"
    API_V1_PREFIX: str = "/api"
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # LLM 配置（按需从环境变量读取）
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY")
    LLM_MODEL: str = "deepseek-chat"

    # embedding 配置
    EMBEDDING_MODEL: str = "BAAI/bge-m3"

    # 日志配置
    LOG_LEVEL: str = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    LOG_FILE: str = ""  # 留空则仅输出到控制台；填写路径则同时写入文件


    # 数据库配置（SQLAlchemy 连接用）
    MYSQL_HOST: str = os.getenv("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT: str = os.getenv("MYSQL_PORT", "3306")
    MYSQL_USER: str = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD: str = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE: str = os.getenv("MYSQL_DATABASE", "ai_customer_service_system")

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}?charset=utf8mb4"
        )

    # 向量数据库配置
    class MilvusConfig:
        HOST: str = os.getenv("Milvus_HOST")
        PORT: int = os.getenv("Milvus_PORT")
        DATABASE: str = os.getenv("Milvus_DATABASE")


    

settings = Settings()
