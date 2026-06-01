#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jan 16 17:56:45 2026

@author: daizh
"""

import os
import time
import json
import requests

class WeChat():
    def __init__(self):
        """
        配置初始信息
        """
        self.CORPID = "XXXXX"  # 企业ID
        self.CORPSECRET = "XXXXX"  # 应用Secret
        self.AGENTID = "XXXXX"  # 应用Agentid
        self.TOUSER = "XXXXX"  # 接收消息的userid
        self.ACCESS_TOKEN_PATH = "access_token.conf"
        
    def get_access_token(self):
        """
        获取access_token，优先从本地文件读取，如果过期则重新获取
        """
        # 检查本地是否有token文件
        if os.path.exists(self.ACCESS_TOKEN_PATH):
            with open(self.ACCESS_TOKEN_PATH, 'r') as f:
                data = json.load(f)
                # 检查token是否过期（提前30秒过期）
                if time.time() < data.get('expire_time', 0) - 30:
                    return data['access_token']
        
        # 重新获取access_token
        url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={self.CORPID}&corpsecret={self.CORPSECRET}"
        response = requests.get(url)
        result = response.json()
        
        if result['errcode'] == 0:
            access_token = result['access_token']
            expires_in = result['expires_in']
            expire_time = time.time() + expires_in
            
            # 保存到本地文件
            with open(self.ACCESS_TOKEN_PATH, 'w') as f:
                json.dump({
                    'access_token': access_token,
                    'expire_time': expire_time
                }, f)
            return access_token
        else:
            raise Exception(f"获取access_token失败: {result}")
    
    def upload_media(self, image_path):
        """
        上传图片到企业微信，获取media_id
        """
        access_token = self.get_access_token()
        upload_url = f"https://qyapi.weixin.qq.com/cgi-bin/media/upload?access_token={access_token}&type=image"
        
        # 检查文件是否存在
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"图片文件不存在: {image_path}")
        
        # 上传图片
        with open(image_path, 'rb') as f:
            files = {'media': f}
            response = requests.post(upload_url, files=files)
            result = response.json()
            
            if result['errcode'] == 0:
                return result['media_id']
            else:
                raise Exception(f"上传图片失败: {result}")
    
    def send_image(self, image_path, to_user=None):
        """
        发送图片消息
        """
        # 上传图片获取media_id
        media_id = self.upload_media(image_path)
        
        # 获取access_token
        access_token = self.get_access_token()
        
        # 构建消息发送URL
        send_url = f"https://qyapi.weixin.qq.com/cgi-bin/message/send?access_token={access_token}"
        
        # 使用指定的接收人或默认接收人
        touser = to_user if to_user else self.TOUSER
        
        # 构建消息体
        message = {
            "touser": touser,
            "msgtype": "image",
            "agentid": self.AGENTID,
            "image": {
                "media_id": media_id
            },
            "safe": 0  # 0表示非保密消息
        }
        
        # 发送消息
        response = requests.post(send_url, json=message)
        result = response.json()
        
        if result['errcode'] == 0:
            print(f"微信推送成功")
            return True
        else:
            print(f"微信推送失败: {result}")
            return False
        
        
    def send_text(self, content):
        """
        发送文字消息
        :param content: 要发送的文本内容
        """
        # 获取access_token
        access_token = self.get_access_token()
        
        # 构建消息发送URL
        send_url = f"https://qyapi.weixin.qq.com/cgi-bin/message/send?access_token={access_token}"
        
        # 构建消息体
        message = {
            "touser": self.TOUSER,
            "msgtype": "text",
            "agentid": self.AGENTID,
            "text": {
                "content": content
            },
            "safe": 0  # 0表示非保密消息
        }
        
        # 发送消息
        response = requests.post(send_url, json=message)
        result = response.json()
        
        if result['errcode'] == 0:
            # print(f"微信文字推送成功")
            return True
        else:
            print(f"微信文字推送失败: {result}")
            return False
        
# 使用示例
if __name__ == "__main__":
    # 创建微信机器人实例
    wechat = WeChat()
    
    # 发送图片
    image_path = "example.jpg"  # 替换为你的图片路径
    if os.path.exists(image_path):
        wechat.send_image(image_path)
    else:
        print(f"图片文件不存在: {image_path}")
    
