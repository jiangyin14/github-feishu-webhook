"""
配置管理模块
用于加载和管理应用程序的配置信息
"""

import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


class Config:
    """应用程序配置类"""
    
    # 飞书配置
    FEISHU_WEBHOOK_URL = os.getenv('FEISHU_WEBHOOK_URL')
    
    # GitHub配置
    GITHUB_WEBHOOK_SECRET = os.getenv('GITHUB_WEBHOOK_SECRET')
    
    # 服务器配置
    HOST = os.getenv('HOST', '0.0.0.0')
    PORT = int(os.getenv('PORT', 5000))
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    
    @classmethod
    def validate(cls):
        """验证必要的配置是否存在"""
        if not cls.FEISHU_WEBHOOK_URL:
            raise ValueError("FEISHU_WEBHOOK_URL 环境变量未设置")
        
        return True