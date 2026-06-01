#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Jan 24 11:19:44 2026

@author: daizh
"""

import os
from datetime import datetime
from ftplib import FTP, error_perm


class FTPClient:
    """
    FTP客户端类，提供FTP连接和文件操作功能
    """
    
    def __init__(self, host, username, password, port=21):
        self.host = host
        self.username = username
        self.password = password
        self.port = port
        self.ftp = None
        self.is_connected = False
        
    def connect(self, timeout=30):
        try:
            self.ftp = FTP()
            self.ftp.encoding = 'gbk'
            self.ftp.connect(self.host, self.port, timeout=timeout)
            self.ftp.login(self.username, self.password)
            self.is_connected = True
            return True
        except Exception as e:
            print(f"FTP连接失败: {str(e)}")
            self.is_connected = False
            return False
    
    def disconnect(self):
        if self.ftp and self.is_connected:
            try:
                self.ftp.quit()
            except:
                try:
                    self.ftp.close()
                except:
                    pass
            self.ftp = None
            self.is_connected = False
    
    def create_directory(self, remote_dir):
        """
        创建FTP目录（如果不存在）
        
        参数:
            remote_dir: 远程目录路径
        """
        if not self.is_connected:
            raise ConnectionError("FTP未连接")
        
        try:
            # 保存当前目录位置
            current_dir = self.ftp.pwd()
            
            # 尝试切换到根目录
            try:
                self.ftp.cwd('/')
            except:
                pass
            
            # 分割目录路径
            directories = remote_dir.strip('/').split('/')
            
            # 逐级创建目录
            for directory in directories:
                if not directory:
                    continue
                
                try:
                    # 尝试进入目录
                    self.ftp.cwd(directory)
                except error_perm:
                    try:
                        # 创建目录
                        self.ftp.mkd(directory)
                        self.ftp.cwd(directory)
                    except Exception as e:
                        print(f"创建目录失败 {directory}: {str(e)}")
                        # 恢复到原始目录
                        try:
                            self.ftp.cwd(current_dir)
                        except:
                            pass
                        return False
                except Exception as e:
                    print(f"访问目录失败 {directory}: {str(e)}")
                    # 恢复到原始目录
                    try:
                        self.ftp.cwd(current_dir)
                    except:
                        pass
                    return False
            
            # 恢复到原始目录
            try:
                self.ftp.cwd(current_dir)
            except:
                pass
            return True
            
        except Exception as e:
            print(f"创建目录过程中发生错误: {str(e)}")
            return False
    
    def file_exists(self, remote_path):
        """
        检查FTP上文件是否存在
        
        参数:
            remote_path: 远程文件路径
            
        返回:
            bool: 文件是否存在
        """
        if not self.is_connected:
            raise ConnectionError("FTP未连接")
        
        try:
            # 分离目录和文件名
            remote_dir, filename = os.path.split(remote_path)
            
            # 保存当前目录位置
            current_dir = self.ftp.pwd()
            
            try:
                # 切换到目标目录
                if remote_dir:
                    try:
                        self.ftp.cwd(remote_dir)
                    except:
                        # 目录不存在，文件肯定也不存在
                        return False
                
                # 获取目录文件列表
                file_list = []
                try:
                    self.ftp.retrlines('NLST', file_list.append)
                except:
                    # 如果NLST失败，尝试LIST命令
                    file_list = self.ftp.nlst()
                
                # 检查文件是否存在
                exists = filename in file_list
                
                # 返回原来的目录
                try:
                    self.ftp.cwd(current_dir)
                except:
                    pass
                
                return exists
                
            except error_perm:
                # 目录不存在，文件肯定也不存在
                try:
                    self.ftp.cwd(current_dir)
                except:
                    pass
                return False
                
        except Exception as e:
            print(f"检查文件存在性失败: {str(e)}")
            return False
    
    def upload(self, local_path, remote_path, overwrite=False):
        """
        上传文件到FTP
        
        参数:
            local_path: 本地文件路径
            remote_path: 远程文件路径
            overwrite: 是否覆盖已存在的文件 (默认False)
            
        返回:
            bool: 上传是否成功
        """
        if not self.is_connected:
            raise ConnectionError("FTP未连接")
        
        if not os.path.exists(local_path):
            raise FileNotFoundError(f"本地文件不存在: {local_path}")
        
        try:
            # 分离远程路径的目录和文件名
            remote_dir, filename = os.path.split(remote_path)
            
            # 检查文件是否已存在（如果存在且不覆盖，则跳过上传）
            if not overwrite:
                if self.file_exists(remote_path):
                    # print(f"文件已存在，跳过上传: {remote_path}")
                    return True
            
            # 如果有目录，确保目录存在
            if remote_dir:
                if not self.create_directory(remote_dir):
                    print(f"创建目录失败: {remote_dir}")
                    return False
            
            # 切换到目标目录（如果有）
            if remote_dir:
                self.ftp.cwd(remote_dir)
            
            # 上传文件
            with open(local_path, 'rb') as fp:
                # 使用二进制传输模式
                self.ftp.storbinary(f'STOR {filename}', fp)
            
            # print(f"文件已成功上传至FTP: {remote_path}")
            return True
            
        except Exception as e:
            print(f"上传文件失败: {str(e)}")
            return False
    

def uploadftp(catalog=None):
    """
    上传文件到FTP
    
    参数:
        catalog: 包含地震目录信息的字典
    """
    if catalog is None:
        print("错误: 未提供catalog参数")
        return
    
    
    
    # FTP连接信息
    HOST = '127.0.0.1'
    USERNAME = 'root'
    PASSWORD = 'rootme'
    
    print(f"正在将结果上传至FTP ({HOST})")
    
    # 检查必要信息
    required_keys = ['cata_id', 'ori_time', 'loc_name', 'magnitude']
    for key in required_keys:
        if key not in catalog:
            print(f"错误: catalog中缺少必要的键: {key}")
            return
    
    try:
        # 解析时间字符串
        try:
            # 尝试带毫秒的格式
            ori_time = datetime.strptime(catalog['ori_time'], "%Y-%m-%d %H:%M:%S.%f")
        except ValueError:
            # 如果不带毫秒，尝试普通格式
            try:
                ori_time = datetime.strptime(catalog['ori_time'], "%Y-%m-%d %H:%M:%S")
            except ValueError:
                print(f"错误: 无法解析时间格式: {catalog['ori_time']}")
                return
        
        year = ori_time.strftime('%Y')
        month = ori_time.strftime('%Y-%m')
        day = ori_time.strftime('%Y-%m-%d')
        remote_dir = f"/山东地震台（预报中心）/震后应急自动化产品/{year}/{month}/{day}"
        
        # 本地文件路径
        local_dir = os.path.join("./Data", catalog['cata_id'], "SKHASH/Output")
        local_file = os.path.join(local_dir, "Meca.pdf")
        
        # 检查本地文件是否存在
        if not os.path.exists(local_file):
            print(f"错误: 本地文件不存在: {local_file}")
            return
        
        # 构建中文文件名
        remote_filename = f"{ori_time.year}年{ori_time.month:02d}月{ori_time.day:02d}日{catalog['loc_name']}M{catalog['magnitude']:.1f}地震震源机制解.pdf"
        
        # 构建远程路径
        remote_path = os.path.join(remote_dir, remote_filename)
        
        # 创建FTP客户端并连接
        ftp_client = FTPClient(HOST, USERNAME, PASSWORD)
        try:
            if ftp_client.connect():
                # 上传文件（不覆盖已存在的文件）
                success = ftp_client.upload(local_file, remote_path, overwrite=False)
                if success:
                    print(f"已上传至: {remote_dir}")
                    # print(f"文件名：{remote_filename}")
                else:
                    print("上传失败")
            else:
                print("无法连接到FTP服务器")
        finally:
            ftp_client.disconnect()
            
    except Exception as e:
        print(f"上传过程中发生错误: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    catalog = {
        'cata_id': 'SD.20260121170627.008',
        'ori_time': '2026-01-21 17:03:05.500',
        'epi_lat': 36.57,
        'epi_lon': 122.00,
        'magnitude': 2.9,
        'foc_depth': 8,
        'loc_name': '山东威海市文登区海域'
    }
    
    uploadftp(catalog=catalog)