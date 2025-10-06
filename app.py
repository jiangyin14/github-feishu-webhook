"""
GitHub到飞书Webhook转发服务
主应用程序入口
"""

import hashlib
import hmac
import json
import logging
from flask import Flask, request, jsonify
from config import Config
from github_parser import GitHubEventParser
from feishu_sender import FeishuSender

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 创建Flask应用
app = Flask(__name__)

# 初始化组件
github_parser = GitHubEventParser()
feishu_sender = FeishuSender()


def verify_github_signature(payload_body, signature_header):
    """
    验证GitHub Webhook签名
    
    Args:
        payload_body: 请求体内容
        signature_header: GitHub签名头
    
    Returns:
        bool: 签名是否有效
    """
    if not Config.GITHUB_WEBHOOK_SECRET:
        logger.warning("未配置GitHub Webhook密钥，跳过签名验证")
        return True
    
    if not signature_header:
        logger.error("缺少GitHub签名头")
        return False
    
    # 提取签名
    try:
        sha_name, signature = signature_header.split('=')
    except ValueError:
        logger.error("无效的签名格式")
        return False
    
    if sha_name != 'sha256':
        logger.error("不支持的签名算法")
        return False
    
    # 计算期望的签名
    mac = hmac.new(
        Config.GITHUB_WEBHOOK_SECRET.encode('utf-8'),
        msg=payload_body,
        digestmod=hashlib.sha256
    )
    expected_signature = mac.hexdigest()
    
    # 比较签名
    return hmac.compare_digest(expected_signature, signature)


@app.route('/webhook', methods=['POST'])
def github_webhook():
    """
    处理GitHub Webhook请求
    
    Returns:
        JSON响应
    """
    try:
        # 获取请求数据
        payload_body = request.get_data()
        signature_header = request.headers.get('X-Hub-Signature-256')
        event_type = request.headers.get('X-GitHub-Event')
        
        logger.info(f"收到GitHub事件: {event_type}")
        
        # 验证签名
        if not verify_github_signature(payload_body, signature_header):
            logger.error("GitHub签名验证失败")
            return jsonify({'error': '签名验证失败'}), 401
        
        # 解析JSON数据
        try:
            payload = json.loads(payload_body.decode('utf-8'))
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败: {e}")
            return jsonify({'error': 'JSON格式错误'}), 400
        
        # 解析GitHub事件
        message_data = github_parser.parse_event(event_type, payload)
        
        if not message_data:
            logger.info(f"忽略事件类型: {event_type}")
            return jsonify({'message': '事件已忽略'}), 200
        
        # 发送到飞书
        success = feishu_sender.send_message(message_data)
        
        if success:
            logger.info("消息发送成功")
            return jsonify({'message': '消息发送成功'}), 200
        else:
            logger.error("消息发送失败")
            return jsonify({'error': '消息发送失败'}), 500
            
    except Exception as e:
        logger.error(f"处理Webhook时发生错误: {e}")
        return jsonify({'error': '服务器内部错误'}), 500


@app.route('/health', methods=['GET'])
def health_check():
    """
    健康检查接口
    
    Returns:
        JSON响应
    """
    return jsonify({
        'status': 'healthy',
        'service': 'github-feishu-webhook'
    }), 200


@app.route('/', methods=['GET'])
def index():
    """
    根路径接口
    
    Returns:
        JSON响应
    """
    return jsonify({
        'service': 'GitHub到飞书Webhook转发服务',
        'version': '1.0.0',
        'endpoints': {
            'webhook': '/webhook (POST)',
            'health': '/health (GET)'
        }
    }), 200


if __name__ == '__main__':
    try:
        # 验证配置
        Config.validate()
        logger.info("配置验证通过")
        
        # 启动服务器
        logger.info(f"启动服务器 {Config.HOST}:{Config.PORT}")
        app.run(
            host=Config.HOST,
            port=Config.PORT,
            debug=Config.DEBUG
        )
        
    except Exception as e:
        logger.error(f"启动失败: {e}")
        exit(1)