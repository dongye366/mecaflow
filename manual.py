#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jan 16 10:14:00 2026

@author: daizh
"""

import os
import sys
import pymysql
# 获取当前文件所在路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)
from MecaFlow import mecaflow

class EarthquakeCatalog:
    """地震目录检索类"""
    
    def __init__(self, host="localhost", port=3306, user="root", 
                 password="rootme", database="eqim", table="eq_catalog"):
        """初始化数据库连接参数
        
        Args:
            host: 数据库主机地址
            port: 数据库端口
            user: 数据库用户名
            password: 数据库密码
            database: 数据库名称
            table: 数据表名称
        """
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database
        self.table = table
        self.connection = None
        self.results = []
        
    def connect(self):
        """建立数据库连接
        
        Returns:
            数据库连接对象
        """
        try:
            self.connection = pymysql.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                database=self.database,
                charset='utf8mb4',
                cursorclass=pymysql.cursors.DictCursor
            )
            print(f"成功连接到数据库: {self.host}:{self.port}/{self.database}")
            return self.connection
        except Exception as e:
            print(f"数据库连接失败: {e}")
            raise
    
    def close(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            self.connection = None
            print("数据库连接已关闭")
    
    @staticmethod
    def build_query_conditions(start_time=None, end_time=None, min_mag=None, 
                              max_mag=None, min_lat=None, max_lat=None, 
                              min_lon=None, max_lon=None):
        """构建SQL查询条件和参数（静态方法）
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            min_mag: 最小震级
            max_mag: 最大震级
            min_lat: 最小纬度
            max_lat: 最大纬度
            min_lon: 最小经度
            max_lon: 最大经度
        
        Returns:
            (WHERE子句, 参数列表)的元组
        """
        conditions = []
        params = []
        
        if start_time:
            conditions.append("ori_time >= %s")
            params.append(start_time)
        
        if end_time:
            conditions.append("ori_time <= %s")
            params.append(end_time)
        
        if min_mag is not None:
            conditions.append("magnitude >= %s")
            params.append(min_mag)
        
        if max_mag is not None:
            conditions.append("magnitude <= %s")
            params.append(max_mag)
        
        if min_lat is not None:
            conditions.append("epi_lat >= %s")
            params.append(min_lat)
        
        if max_lat is not None:
            conditions.append("epi_lat <= %s")
            params.append(max_lat)
        
        if min_lon is not None:
            conditions.append("epi_lon >= %s")
            params.append(min_lon)
        
        if max_lon is not None:
            conditions.append("epi_lon <= %s")
            params.append(max_lon)
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        return where_clause, params
    
    def retrieve(self, start_time=None, end_time=None, min_mag=None, 
                max_mag=None, min_lat=None, max_lat=None, min_lon=None, 
                max_lon=None, limit=None, order_by="ori_time DESC"):
        """检索地震目录数据
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            min_mag: 最小震级
            max_mag: 最大震级
            min_lat: 最小纬度
            max_lat: 最大纬度
            min_lon: 最小经度
            max_lon: 最大经度
            limit: 返回记录数限制
            order_by: 排序方式
        
        Returns:
            地震目录列表
        """
        # 确保有数据库连接
        if not self.connection:
            self.connect()
        
        try:
            with self.connection.cursor() as cursor:
                # 构建查询条件和参数
                where_clause, params = self.build_query_conditions(
                    start_time, end_time, min_mag, max_mag, 
                    min_lat, max_lat, min_lon, max_lon
                )
                
                # 构建SQL查询
                sql = f"""
                SELECT 
                    cata_id, ori_time, epi_lat, epi_lon, magnitude, foc_depth,loc_name
                FROM {self.table}
                WHERE {where_clause}
                ORDER BY {order_by}
                """
                
                # 添加LIMIT子句
                if limit is not None:
                    sql += " LIMIT %s"
                    params.append(limit)
                
                # print(f"执行查询: {sql}")
                # print(f"查询参数: {params}")
                
                # 执行查询
                cursor.execute(sql, params)
                
                # 获取结果
                results = cursor.fetchall()
                
                # 将结果转换为字典列表
                self.results = []
                for row in results:
                    earthquake = {
                        'cata_id': row.get('cata_id'),
                        'ori_time': row.get('ori_time'),
                        'epi_lat': row.get('epi_lat'),
                        'epi_lon': row.get('epi_lon'),
                        'magnitude': row.get('magnitude'),
                        'foc_depth': row.get('foc_depth'),
                        'loc_name': row.get('loc_name')
                    }
                    self.results.append(earthquake)
                
                print(f"检索到 {len(self.results)} 条地震记录")
                return self.results
                
        except Exception as e:
            print(f"数据库查询失败: {e}")
            raise
    
 
    
    def __enter__(self):
        """支持上下文管理器"""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文时关闭连接"""
        self.close()


# 使用示例
if __name__ == "__main__":
    
    connect = EarthquakeCatalog(host="127.0.0.1",
                                user="rootme",
                                password="rootme",
                                database="gshare",
                                table="eq_catalog")
    
    try:
        connect.connect()
        
        # 检索特定区域的地震
        catalogs = connect.retrieve(start_time="2026-01-28", 
                                    end_time="2026-01-30",
                                    min_lat=34,
                                    max_lat=39,
                                    min_lon=114,
                                    max_lon=125,
                                    min_mag=2,
                                    order_by="ori_time DESC")
        
        for catalog in catalogs:
            
            catalog['ori_time'] = catalog['ori_time'].strftime("%Y-%m-%d %H:%M:%S.%f")
            # print(catalog)
            try:
                mecaflow(
                    catalog=catalog,
                    jopens_ip="127.0.0.1",
                    jopens_user="rootme",
                    jopens_pwd="rootme",
                    eqim_ip="127.0.0.1",
                    eqim_user="rootme",
                    eqim_pwd="rootme"
                )
    
            except SystemExit as e:
                print(f"mecaflow退出码: {e.code}")
            except Exception as e:
                print(f"mecaflow执行异常: {e}")
                
    except Exception as e:
        print(f"检索失败: {e}")
    finally:
        connect.close()