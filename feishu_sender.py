"""
飞书消息发送器
用于格式化消息并发送到飞书Webhook
"""

import json
import logging
import requests
from typing import Dict, Any, Optional
from config import Config

logger = logging.getLogger(__name__)


class FeishuSender:
    """飞书消息发送器类"""
    
    def __init__(self):
        """初始化发送器"""
        self.webhook_url = Config.FEISHU_WEBHOOK_URL
        self.timeout = 10  # 请求超时时间（秒）
    
    def send_message(self, message_data: Dict[str, Any]) -> bool:
        """
        发送消息到飞书
        
        Args:
            message_data: 消息数据
        
        Returns:
            发送是否成功
        """
        try:
            # 格式化消息
            formatted_message = self._format_message(message_data)
            
            if not formatted_message:
                logger.error("消息格式化失败")
                return False
            
            # 发送HTTP请求
            response = requests.post(
                self.webhook_url,
                json=formatted_message,
                timeout=self.timeout,
                headers={'Content-Type': 'application/json'}
            )
            
            # 检查响应
            if response.status_code == 200:
                result = response.json()
                if result.get('code') == 0:
                    logger.info("消息发送成功")
                    return True
                else:
                    logger.error(f"飞书API返回错误: {result}")
                    return False
            else:
                logger.error(f"HTTP请求失败: {response.status_code} - {response.text}")
                return False
                
        except requests.exceptions.Timeout:
            logger.error("请求超时")
            return False
        except requests.exceptions.RequestException as e:
            logger.error(f"请求异常: {e}")
            return False
        except Exception as e:
            logger.error(f"发送消息时发生未知错误: {e}")
            return False
    
    def _format_message(self, message_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        格式化消息为飞书卡片格式
        
        Args:
            message_data: 原始消息数据
        
        Returns:
            格式化后的飞书消息
        """
        message_type = message_data.get('type')
        
        if message_type == 'issue':
            return self._format_issue_message(message_data)
        elif message_type == 'pull_request':
            return self._format_pull_request_message(message_data)
        elif message_type == 'push':
            return self._format_push_message(message_data)
        else:
            logger.error(f"不支持的消息类型: {message_type}")
            return None
    
    def _format_issue_message(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        格式化Issue消息
        
        Args:
            data: Issue数据
        
        Returns:
            飞书卡片消息
        """
        # 状态颜色映射
        color_map = {
            'opened': 'green',
            'closed': 'red',
            'reopened': 'orange'
        }
        
        # 构建标签文本
        labels_text = ''
        if data.get('labels'):
            labels_text = f"🏷️ **标签**: {', '.join(data['labels'])}\n"
        
        # 构建指派人文本
        assignees_text = ''
        if data.get('assignees'):
            assignees_text = f"👤 **指派给**: {', '.join(data['assignees'])}\n"
        
        # 构建描述文本
        body_text = ''
        if data.get('body'):
            body_text = f"\n📝 **描述**:\n{data['body']}"
        
        return {
            "msg_type": "interactive",
            "card": {
                "config": {
                    "wide_screen_mode": True
                },
                "header": {
                    "title": {
                        "tag": "plain_text",
                        "content": f"📋 Issue {data['action_text']}"
                    },
                    "template": color_map.get(data['action'], 'blue')
                },
                "elements": [
                    {
                        "tag": "div",
                        "text": {
                            "tag": "lark_md",
                            "content": f"**#{data['number']} {data['title']}**\n\n"
                                     f"📁 **仓库**: [{data['repository']['full_name']}]({data['repository']['url']})\n"
                                     f"👨‍💻 **操作者**: [{data['sender']['login']}]({data['sender']['url']})\n"
                                     f"🔗 **链接**: [查看Issue]({data['url']})\n"
                                     f"📊 **状态**: {data['state']}\n"
                                     f"{labels_text}"
                                     f"{assignees_text}"
                                     f"{body_text}"
                        }
                    }
                ]
            }
        }
    
    def _format_pull_request_message(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        格式化Pull Request消息
        
        Args:
            data: Pull Request数据
        
        Returns:
            飞书卡片消息
        """
        # 状态颜色映射
        color_map = {
            'opened': 'green',
            'closed': 'red',
            'reopened': 'orange',
            'merged': 'purple'
        }
        
        # 构建标签文本
        labels_text = ''
        if data.get('labels'):
            labels_text = f"🏷️ **标签**: {', '.join(data['labels'])}\n"
        
        # 构建审核者文本
        reviewers_text = ''
        if data.get('reviewers'):
            reviewers_text = f"👥 **审核者**: {', '.join(data['reviewers'])}\n"
        
        # 构建统计信息
        stats_text = f"📊 **统计**: {data.get('commits', 0)} 提交, +{data.get('additions', 0)} -{data.get('deletions', 0)}, {data.get('changed_files', 0)} 文件\n"
        
        # 构建描述文本
        body_text = ''
        if data.get('body'):
            body_text = f"\n📝 **描述**:\n{data['body']}"
        
        # 草稿标识
        draft_text = '🚧 **草稿** ' if data.get('draft') else ''
        
        return {
            "msg_type": "interactive",
            "card": {
                "config": {
                    "wide_screen_mode": True
                },
                "header": {
                    "title": {
                        "tag": "plain_text",
                        "content": f"🔀 Pull Request {data['action_text']}"
                    },
                    "template": color_map.get(data['action'], 'blue')
                },
                "elements": [
                    {
                        "tag": "div",
                        "text": {
                            "tag": "lark_md",
                            "content": f"**#{data['number']} {draft_text}{data['title']}**\n\n"
                                     f"📁 **仓库**: [{data['repository']['full_name']}]({data['repository']['url']})\n"
                                     f"👨‍💻 **操作者**: [{data['sender']['login']}]({data['sender']['url']})\n"
                                     f"🔗 **链接**: [查看PR]({data['url']})\n"
                                     f"🌿 **分支**: {data.get('head_branch', '')} → {data.get('base_branch', '')}\n"
                                     f"📊 **状态**: {data['state']}\n"
                                     f"{stats_text}"
                                     f"{labels_text}"
                                     f"{reviewers_text}"
                                     f"{body_text}"
                        }
                    }
                ]
            }
        }
    
    def _format_push_message(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        格式化Push消息
        
        Args:
            data: Push数据
        
        Returns:
            飞书卡片消息
        """
        # 构建提交列表
        commits_text = ''
        if data.get('commits'):
            commits_text = '\n📝 **提交记录**:\n'
            for commit in data['commits']:
                commits_text += f"• [`{commit['id']}`]({commit.get('url', '')}) {commit['message']} - {commit['author']}\n"
        
        # 强制推送标识
        forced_text = '⚠️ **强制推送** ' if data.get('forced') else ''
        
        return {
            "msg_type": "interactive",
            "card": {
                "config": {
                    "wide_screen_mode": True
                },
                "header": {
                    "title": {
                        "tag": "plain_text",
                        "content": f"📤 代码推送"
                    },
                    "template": "orange" if data.get('forced') else "blue"
                },
                "elements": [
                    {
                        "tag": "div",
                        "text": {
                            "tag": "lark_md",
                            "content": f"**{forced_text}推送到 {data['branch']} 分支**\n\n"
                                     f"📁 **仓库**: [{data['repository']['full_name']}]({data['repository']['url']})\n"
                                     f"👨‍💻 **推送者**: [{data['sender']['login']}]({data['sender']['url']})\n"
                                     f"🌿 **分支**: {data['branch']}\n"
                                     f"📊 **提交数**: {data['commits_count']}\n"
                                     f"🔗 **对比**: [查看变更]({data.get('compare_url', '')})\n"
                                     f"{commits_text}"
                        }
                    }
                ]
            }
        }
    
    def send_test_message(self) -> bool:
        """
        发送测试消息
        
        Returns:
            发送是否成功
        """
        test_message = {
            "msg_type": "text",
            "content": {
                "text": "🎉 GitHub到飞书Webhook服务测试消息\n服务运行正常！"
            }
        }
        
        try:
            response = requests.post(
                self.webhook_url,
                json=test_message,
                timeout=self.timeout,
                headers={'Content-Type': 'application/json'}
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get('code') == 0
            return False
            
        except Exception as e:
            logger.error(f"发送测试消息失败: {e}")
            return False