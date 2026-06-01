#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Jan 13 13:07:23 2026

@author: daizh
"""

import os
import sys
import pymysql
import warnings
import pandas as pd
from datetime import datetime, timedelta
from obspy import read, UTCDateTime
from obspy.geodetics import gps2dist_azimuth
from obspy.core import AttribDict

# 获取当前文件所在路径，添加模块搜索路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

# 导入自定义的Jopens数据下载模块
from JopensAws import JopensAws


def filter_stations(stations):
    """
    筛选台站列表，保留指定位置代码的台站
    
    位置代码优先级：'00' > '20'
    如果一个台站同时有'00'和'20'，只保留'00'位置的记录
    
    参数:
        stations: 台站列表，格式为"NETWORK.STATION.LOCATION.CHANNEL"
        
    返回:
        list: 筛选后的台站列表
    """
    
    # 使用字典按台站分组管理
    station_dict = {}
    
    # 处理每个台站标识符
    for station in stations:
        try:
            # 解析台站标识符为四个部分
            parts = station.split('.')
            if len(parts) != 4:
                continue
            
            # 解包各组成部分
            net, sta, loc, cha = parts
            
            # 只处理位置代码为'00'或'20'的台站
            if loc not in ['00','20']:
                continue
            
            # 创建台站唯一标识（网络+台站名）
            station_key = f"{net}.{sta}"
            
            # 初始化台站记录
            if station_key not in station_dict:
                station_dict[station_key] = {'00': [], '20': []}
            
            # 按位置代码分类存储
            station_dict[station_key][loc].append(station)
        
        except Exception as e:
            # 跳过处理出错的台站
            print(f"处理台站'{station}'时出错: {e}")
            continue
    
    # 按优先级筛选台站
    filtered_stations = []
    
    for station_key, loc_dict in station_dict.items():
        # 优先选择'00'位置代码
        if loc_dict['00']:
            filtered_stations.extend(loc_dict['00'])
        # 其次选择'20'位置代码
        elif loc_dict['20']:
            filtered_stations.extend(loc_dict['20'])

    # 返回筛选后的台站列表
    return filtered_stations


def read_station_info(host=None, user=None, password=None):
    """
    从数据库读取台站基本信息
    
    参数:
        host: 数据库主机地址
        user: 数据库用户名
        password: 数据库密码
        
    返回:
        pd.DataFrame: 台站信息DataFrame，包含经纬度、高程等信息
        如果连接失败则返回None
    """
    
    # 忽略特定警告
    warnings.filterwarnings('ignore', category=UserWarning)
    
    try:
        # 创建数据库连接
        connection = pymysql.connect(host=host,
                                     user=user,
                                     password=password,
                                     database='jopens',  # 数据库名
                                     port=3306,          # MySQL默认端口
                                     charset='gbk'       # 字符编码
                                     )
        
        # 定义SQL查询语句，获取台站基本信息
        sql = """
        SELECT Net_code, Sta_code, Sta_lat, Sta_lon, Sta_elev 
        FROM Station_info
        """
        
        # 使用pandas直接读取为DataFrame
        df = pd.read_sql(sql, connection)

        return df
            
    except pymysql.Error as e:
        # 数据库连接或查询失败
        print(f"数据库连接或查询失败: {e}")
        return None
        
    except Exception as e:
        # 其他数据处理错误
        print(f"数据处理失败: {e}")
        return None
        
    finally:
        # 确保数据库连接被关闭
        if 'connection' in locals() and connection.open:
            connection.close()

def fname_phasenet(cata_id=None):
    """
    为PhaseNet模型创建波形文件列表
    
    功能：遍历指定事件的SAC波形文件，生成PhaseNet所需的输入文件列表
    
    参数:
        cata_id : string, 地震事件编码
    
    返回:
        None，直接在指定目录生成fname.csv文件
    """
    
    print("*" * 25 + " [2/6] P/S 震相到时拾取 " + "*" * 25)
    
    # 检查参数
    if not cata_id:
        print("错误: cata_id参数为空")
        sys.exit(1)
        
    # 波形文件路径
    wave_dir = os.path.join('./Data', cata_id, 'SAC')
    
    # 检查波形目录是否存在
    if not os.path.exists(wave_dir):
        print(f"错误: 波形目录不存在: {wave_dir}")
        sys.exit(1)
        
    # 输出文件保存路径
    fname_dir = f"./Data/{cata_id}"
    if not os.path.exists(fname_dir):
        os.makedirs(fname_dir)
        
    # 初始化输出文本
    text = "fname E N Z"
    eventID = ''
    
    # 遍历波形文件
    try:
        files = []
        for root, dirs, files_in_dir in os.walk(wave_dir):
            files.extend(files_in_dir)
            
        if not files:
            print(f"警告: 在目录 {wave_dir} 中未找到波形文件")
            return
            
        files.sort()  # 按文件名排序
        for file in files:
            # 提取文件名前缀作为台站标识
            eventID_ = file[:-8]  # 去除最后8个字符（_HHN.SAC）
            
            # 如果是新台站，换行开始新记录
            if eventID_ != eventID:
                text += "\n" + eventID_
                text += " " + file
                eventID = eventID_
            # 如果是同一台站的其他通道，追加到当前行
            else:
                text += " " + file
    except Exception as e:
        print(f"错误: 遍历波形文件失败: {e}")
        sys.exit(1)
    
    # 保存波形文件列表
    fname = 'fname.csv'
    try:
        with open(os.path.join(fname_dir, fname), 'w') as openfile:
            openfile.write(text)
    except Exception as e:
        print(f"错误: 保存波形文件列表失败: {e}")
        sys.exit(1)
        
    print(f"波形文件列表已保存到: {os.path.join(fname_dir, fname)}")


def creat_phase(catalog=None):
    """
    创建震相文件
    
    功能：从官方震相文件中提取与当前地震匹配的震相信息，
          生成SKHASH格式的震相文件
    
    参数:
        catalog: 地震目录信息字典
    
    返回:
        None，直接生成phase.dat文件
    """
    
    print("正在整理关联震相数据...")
    # 检查参数
    if not catalog:
        print("错误: catalog参数为空")
        sys.exit(1)
        
    required_keys = ['ori_time', 'cata_id']
    for key in required_keys:
        if key not in catalog:
            print(f"错误: catalog中缺少必要的键 '{key}'")
            sys.exit(1)
            
    # 解析发震时间
    try:
        ori_time = datetime.strptime(catalog['ori_time'], "%Y-%m-%d %H:%M:%S.%f")
    except ValueError as e:
        print(f"错误: 时间格式解析失败: {e}")
        print(f"时间字符串: {catalog['ori_time']}")
        sys.exit(1)

    # 检查震相文件是否存在
    fphase = os.path.join('./Data', catalog["cata_id"], 'REAL/phase_allday.txt')
    if not os.path.exists(fphase):
        print(f"错误: 震相文件不存在: {fphase}")
        sys.exit(1)
    
    copy = False
    phase = {}
    with open(fphase,'r') as f:
        for i, line in enumerate(f):
            # 处理地震事件行
            if line.startswith('#'):
                _, year, month, day, hour, minute, second, _, _, _, _, _, _, _, _ = line.split()
                # REAL关联震相的发震时间
                otime = f"{year}-{month}-{day} {hour}:{minute}:{second}"  
                otime = datetime.strptime(otime, "%Y-%m-%d %H:%M:%S.%f")
                
                # 检查时间差是否在1.5秒以内(REAL关联震相的发震时间与地震目录发震时间的时间差)
                delta_s = abs((ori_time - otime).total_seconds())
                if delta_s > 3:
                    # 不保存后续震相数据
                    copy = False
                else:
                    copy = True
                    otime_ = otime.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
                    event_str = f"#{catalog['cata_id']},{otime_},{catalog['epi_lat']},{catalog['epi_lon']},{catalog['magnitude']},{catalog['foc_depth']}"
                    phase[event_str] = {}
            # 震相到时数据行
            else:
                # 确保只处理关联地震中与地震目录中地震对应的数据
                if copy:
                    sta, tt, pro, pha = line.strip('\n').split()
                    if sta not in phase[event_str].keys():
                        phase[event_str][sta] = {}
                    # 震相走时转换为震相到时
                    phase[event_str][sta][pha] = otime + timedelta(seconds=float(tt))

    if len(phase) > 0:
        phase_str = ""
        for event_str in phase:
            phase_str += event_str
            for sta in phase[event_str]:
                phase_str += "\n" + sta
                if 'P' in phase[event_str][sta]:
                    phase_str += "," + phase[event_str][sta]["P"].strftime("%Y-%m-%dT%H:%M:%S.%fZ")
                else:
                    phase_str += ",-1"
                if 'S' in phase[event_str][sta]:
                    phase_str += "," + phase[event_str][sta]["S"].strftime("%Y-%m-%dT%H:%M:%S.%fZ")
                else:
                    phase_str += ",-1"
        
        # 创建震相目录并保存文件
        fdir = os.path.join("Data", catalog['cata_id'], "phase")
        os.makedirs(fdir, exist_ok=True)
        fname = os.path.join(fdir, "phase.dat")
        try:
            with open(fname, "w") as f:
                f.write(phase_str)
            print(f"震相文件已保存到: {fname}")
        except Exception as e:
            print(f"错误: 保存震相文件失败: {e}")
            sys.exit(1)
            
    else:
        print("错误: 未找到匹配的震相数据")
        sys.exit(1)


