#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jan 16 08:50:18 2026

@author: daizh
地震目录实时监控与自动处理系统
当检测到新地震事件时，自动触发mecaflow处理流程
"""


import os
import sys
import pymysql
import logging
import multiprocessing

from pymysqlreplication import BinLogStreamReader
from pymysqlreplication.row_event import WriteRowsEvent

# 获取当前文件所在路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)
from MecaFlow import mecaflow

# 基本配置
logging.basicConfig(
    level=logging.INFO,  # 设置日志级别
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)


def run_mecaflow_process(catalog=None, queue=None,
                        jopens_ip="127.0.0.0", jopens_user="root",
                        jopens_pwd="rootme", eqim_ip="127.0.0.0",
                        eqim_user="root", eqim_pwd="rootme"):
    """在子进程中执行mecaflow处理流程"""
    try:
        mecaflow(
            catalog=catalog,
            jopens_ip=jopens_ip,
            jopens_user=jopens_user,
            jopens_pwd=jopens_pwd,
            eqim_ip=eqim_ip,
            eqim_user=eqim_user,
            eqim_pwd=eqim_pwd
        )
        logging.info("mecaflow处理完成")
    except SystemExit as e:
        logging.error(f"mecaflow退出码: {e.code}")
    except Exception as e:
        logging.error(f"mecaflow执行异常: {e}")
        

class EarthquakeMonitor:
    """MySQL地震目录实时监控器"""
    
    def __init__(self, 
                 eqim_ip="127.0.0.1", eqim_user="root", eqim_pwd="rootme",
                 jopens_ip="127.0.0.1", jopens_user="root", jopens_pwd="rootme",
                 min_mag=1.5, database="gshare", table="eq_catalog"):
        
        
        """初始化监控器配置"""
        self.mysql_config = {
            "host": eqim_ip,
            "port": 3306,
            "user": eqim_user,
            "passwd": eqim_pwd,
            "charset": "utf8mb4",
            "database": database
        }
        
        self.jopens_ip   = jopens_ip
        self.jopens_user = jopens_user
        self.jopens_pwd  = jopens_pwd
        self.eqim_ip     = eqim_ip
        self.eqim_user   = eqim_user
        self.eqim_pwd    = eqim_pwd
        self.database    = database
        self.table       = table
        self.min_mag     = min_mag
        
        self.server_id   = 201
        self.connection  = None
        self.column_names= []
        self.is_running  = True

    def connect_db(self):
        """建立数据库连接"""
        try:
            self.connection = pymysql.connect(**self.mysql_config)
            logging.info("数据库连接成功")
            return True
        except pymysql.Error as e:
            logging.error(f"数据库连接失败: {e}")
            
            return False
    
    def get_table_structure(self):
        """获取表结构信息"""
        try:
            if not self.connection:
                logging.error("数据库未连接")
                return False
            
            with self.connection.cursor() as cursor:
                query = f"""
                    SELECT COLUMN_NAME, ORDINAL_POSITION
                    FROM information_schema.columns
                    WHERE table_schema = '{self.database}' 
                    AND table_name = '{self.table}'
                    ORDER BY ORDINAL_POSITION
                """
                cursor.execute(query)
                columns = cursor.fetchall()
                
                if not columns:
                    logging.error(f"表不存在: {self.database}.{self.table}")
                    return False
                
                self.column_names = [col[0] for col in columns]
                # print(f"获取表结构: {len(self.column_names)}列")
                # print(self.column_names)
                return True
                
        except Exception as e:
            logging.error(f"获取表结构失败: {e}")
            return False
    
    def get_binlog_position(self):
        """获取当前binlog位置"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("SHOW MASTER STATUS")
                result = cursor.fetchone()
                if result:
                    log_file, log_pos = result[0], result[1]
                    logging.info(f"开始监听位置: {log_file}:{log_pos}")
                    return log_file, log_pos
        except Exception as e:
            logging.error(f"获取binlog位置失败: {e}")
        
        return "mysql-bin.000001", 4
    
    def map_column_names(self, data):
        """映射列名：UNKNOWN_COL -> 实际列名"""
        result = {}
        
        for key, value in data.items():
            if isinstance(key, str) and key.startswith('UNKNOWN_COL'):
                try:
                    col_index = int(key.replace('UNKNOWN_COL', ''))
                    if 0 <= col_index < len(self.column_names):
                        result[self.column_names[col_index]] = value
                    else:
                        result[key] = value
                except ValueError:
                    result[key] = value
            elif isinstance(key, int):
                if 0 <= key < len(self.column_names):
                    result[self.column_names[key]] = value
                else:
                    result[key] = value
            else:
                result[key] = value
        
        return result
    
    def process_new_event(self, catalog):
        """处理新地震事件"""
        if catalog.get('magnitude', 0) < self.min_mag:
            return
        if catalog.get('foc_depth', 0) == 0:
            return
        
        queue = multiprocessing.Queue()
        process = multiprocessing.Process(target=run_mecaflow_process,
                                          kwargs={ 'catalog': catalog,
                                                   'queue': queue,
                                                   'jopens_ip': self.jopens_ip,
                                                   'jopens_user': self.jopens_user,
                                                   'jopens_pwd': self.jopens_pwd,
                                                   'eqim_ip': self.eqim_ip,
                                                   'eqim_user': self.eqim_user,
                                                   'eqim_pwd': self.eqim_pwd})
                                                    
        logging.info("启动mecaflow处理进程...")
        process.start()
        process.join()
    
    def start_monitoring(self):
        """启动监控服务"""
        if not self.connect_db():
            logging.error("启动失败: 数据库连接错误")
            return
        
        if not self.get_table_structure():
            logging.error("启动失败: 表结构获取错误")
            self.connection.close()
            return
        
        log_file, log_pos = self.get_binlog_position()
        
        logging.info(f"数据库: {self.database}.{self.table}")
        logging.info(f"震级阈值: M={self.min_mag}")
        logging.info("地震目录监控已启动")
        print("-" * 60)
        
        try:
            self.listen_binlog(log_file, log_pos)
        except KeyboardInterrupt:
            logging.info("监控已停止")
        except Exception as e:
            logging.warning(f"监控出错: {e}")
        finally:
            self.cleanup()
    
    def stop_monitoring(self):
        """停止监控服务"""
        logging.info("正在停止监控...")
        self.is_running = False
    
    def listen_binlog(self, log_file, log_pos):
        """监听binlog事件"""
        stream_config = {
            "connection_settings": self.mysql_config,
            "server_id": self.server_id,
            "blocking": True,
            "resume_stream": True,
            "only_events": [WriteRowsEvent],
            "only_schemas": [self.database],
            "only_tables": [self.table],
            "log_file": log_file,
            "log_pos": log_pos,
            "enable_logging":False
        }
        
        try:
            stream = BinLogStreamReader(**stream_config)
            
            for event in stream:
                if not self.is_running:
                    logging.info("监控已停止")
                    break
                
                for row in event.rows:
                    if "values" in row:
                        raw_data = row["values"]
                        catalog = self.map_column_names(raw_data)
                        if 'ori_time' in catalog and catalog['ori_time']:
                            catalog['ori_time'] = catalog['ori_time'].strftime("%Y-%m-%d %H:%M:%S.%f")
                            
                        logging.info("监测到新地震信息:")
                        
                        print("-" * 60)
                        print(f"{catalog['ori_time']} {catalog['epi_lon']:.2f} {catalog['epi_lat']:.2f} {catalog['magnitude']:.1f} {catalog['loc_name']}")
                        print("-" * 60)
                        self.process_new_event(catalog)
        finally:
            if 'stream' in locals():
                stream.close()
    
    def cleanup(self):
        """清理资源"""
        self.is_running = False 
        try:
            if self.connection:
                self.connection.close()
                logging.info("数据库连接已关闭")
        except Exception as e:
            logging.error(f"清理资源出错: {e}")

import re
class SuppressBinlogWarningFilter(logging.Filter):
    """过滤掉binlog相关的特定警告"""
    
    def filter(self, record):
        # 检查是否是我们要过滤的警告
        if record.levelno == logging.WARNING:
            message = record.getMessage()
            patterns = [
                r"Setting The Variable Value BINLOG_ROW_METADATA = FULL",
                r"BINLOG_ROW_IMAGE = FULL",
                r"provide properly mapped column information"
            ]
            
            for pattern in patterns:
                if re.search(pattern, message):
                    return False  # 不记录这条日志
        
        return True  # 记录其他日志

    
if __name__ == "__main__":
        
    # 应用过滤器
    root_logger = logging.getLogger()
    for handler in root_logger.handlers:
        handler.addFilter(SuppressBinlogWarningFilter())
    
    # 创建并启动监控器
    monitor = EarthquakeMonitor(
                                eqim_ip="127.0.0.1",  eqim_user="root", eqim_pwd="rootme",
                                jopens_ip="127.0.0.1", jopens_user="root", jopens_pwd="rootme",
                                min_mag=0.5, database="gshare", table="eq_catalog"
                                )
                                                   
    monitor.start_monitoring()
    
