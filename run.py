#!/usr/bin/env python3
"""
GitHub到飞书Webhook转发服务启动脚本
"""

import sys
import logging
from app import app
from config import Config

def main():
    """主函数"""
    try:
        # 验证配置
        Config.validate()
        print("✅ 配置验证通过")
        
        # 启动信息
        print(f"🚀 启动GitHub到飞书Webhook转发服务")
        print(f"📡 服务地址: http://{Config.HOST}:{Config.PORT}")
        print(f"🔗 Webhook接口: http://{Config.HOST}:{Config.PORT}/webhook")
        print(f"❤️  健康检查: http://{Config.HOST}:{Config.PORT}/health")
        print(f"🐛 调试模式: {'开启' if Config.DEBUG else '关闭'}")
        print("=" * 50)
        
        # 启动Flask应用
        app.run(
            host=Config.HOST,
            port=Config.PORT,
            debug=Config.DEBUG
        )
        
    except ValueError as e:
        print(f"❌ 配置错误: {e}")
        print("💡 请检查 .env 文件中的配置")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n👋 服务已停止")
        sys.exit(0)
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()