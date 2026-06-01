# -*- coding: utf-8 -*-
"""
Created on Wed Apr  1 12:19:05 2026

@author: dzh
"""

import os
import sys
import numpy as np
import matplotlib.pyplot as plt
from obspy import read, UTCDateTime
from datetime import datetime, timedelta
from obspy.geodetics import gps2dist_azimuth

# 获取当前文件所在路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from api import filter_stations



def pre_wave(catalog=None, dir_sac=None, tb=30, ta=180, max_dis=120,plot=False):
    
    
    print("*" * 25 + " [1/6] 地震波形数据预处理 " + "*" * 25)
    # 从catalog中提取地震参数
    ori_time = catalog['ori_time']
    lon = catalog['epi_lon']
    lat = catalog['epi_lat']
    mag = catalog['magnitude']
    loc = catalog['loc_name']
    
    print("-" * 65)
    print(f"  {ori_time} {lat:.2f} {lon:.2f} {mag:.1f} {loc}")
    print("-" * 65)


    # stations = []
    # for root,dirs,files in os.walk(dir_sac):
    #     for file in files:
    #         fdir = os.path.join(root,file)
            
    #         trace = read(fdir,format="SAC",headonly=True)[0]
    #         stats = trace.stats
    #         station = f"{stats.network}.{stats.station}.{stats.location}.{stats.channel}"
    #         if not station in stations:
    #             stations.append(station)
                
    # stations = filter_stations(stations)
    # stations.sort()
    # print(stations)
    
    
    stations = []
    for root,dirs,files in os.walk(dir_sac):
        for file in files:
            names = file.split(".")
            station = f"{names[6]}.{names[7]}.{names[8]}.{names[9]}"
            if not station in stations:
                stations.append(station)
    stations = filter_stations(stations)
    stations.sort()  # 按字母顺序排序
    
    # 设置波形截取时间窗
    try:
        ori_time_dt = datetime.strptime(ori_time, "%Y-%m-%d %H:%M:%S.%f")
    except ValueError as e:
        print(f"错误: 时间格式解析失败: {e}")
        print(f"时间字符串: {ori_time}")
        sys.exit(1)
    
    # 创建SAC文件保存目录
    fdir = os.path.join("./Data", catalog['cata_id'], "SAC")
    os.makedirs(fdir,exist_ok=True)

    # 存放台站信息的字符串
    stationinfo = ""
    
    if plot:
        plt.figure(figsize=(8, 6))
        lag_time = np.arange((tb+ta)*100+1)*0.01 - tb
        
        amp = 5.0
    
    fsac = os.path.join(dir_sac,"*")
    # 读取下载的波形数据
    try:
        stream = read(fsac, format='SAC')
    except Exception as e:
        print(f"错误: 读取波形数据失败: {e}")
        sys.exit(1)
    
    # 数据合并与裁剪
    stream.merge(method=0, fill_value='latest')  # 合并重叠的数据段
    starttime = UTCDateTime(ori_time_dt - timedelta(hours=8))  # 波形时间是UTC，因此将发震时间改为UTC
    stream.trim(starttime=starttime - tb, endtime=starttime + ta)  # 按指定时间窗裁剪
    
    # 存放台站信息的字符串
    stationinfo = ""
    
    # 创建SAC文件保存目录
    fdir = os.path.join("./Data", catalog['cata_id'], "SAC")
    os.makedirs(fdir,exist_ok=True)
    
    if plot:
        plt.figure(figsize=(8, 6))
        lag_time = np.arange((tb+ta)*100+1)*0.01 - tb
        
    # 处理每个波形道
    for trace in stream:
        # 获取道头信息
        stats = trace.stats

        # 筛选通道类型（只保留H和B开头的高宽频带数据）
        if stats.channel[0] not in ['H', 'B']:
            continue

        
        if stats.sampling_rate!=100:
            trace.resample(100)
            
        # 获取台站坐标
        lon1 = stats.sac.stlo
        lat1 = stats.sac.stla
            
        # 计算震中距和方位角
        dis, azi, bazi = gps2dist_azimuth(lat, lon, lat1, lon1)
        dis /= 1000.0  # 转换为km

        # 筛选震中距
        if dis > max_dis:
            continue
            
        # 调整时间为北京时间（UTC+8）
        trace.stats.starttime += 28800
        
        # 设置地震信息到SAC头段
        trace.stats.sac.nzyear = ori_time_dt.year
        trace.stats.sac.nzjday = ori_time_dt.timetuple().tm_yday  # 年积日
        trace.stats.sac.nzhour = ori_time_dt.hour
        trace.stats.sac.nzmin = ori_time_dt.minute
        trace.stats.sac.nzsec = ori_time_dt.second
        trace.stats.sac.nzmsec = ori_time_dt.microsecond / 1000
        trace.stats.sac.evla = lat  # 震中纬度
        trace.stats.sac.evlo = lon  # 震中经度
        trace.stats.sac.evdp = catalog['foc_depth']  # 震源深度
        trace.stats.sac.mag = catalog['magnitude']  # 震级
        
        # 设置台站信息
        trace.stats.sac.dist = dis   # 震中距 (km)
        trace.stats.sac.az = azi     # 从震中到台站的方位角
        trace.stats.sac.baz = bazi   # 从台站到震中的反方位角
        
        # 添加台站代码和网络代码
        trace.stats.sac.kstnm = stats.station
        trace.stats.sac.knetwk = stats.network
        # 添加分量信息
        trace.stats.sac.kcmpnm = stats.channel
        # 添加位置代码
        trace.stats.sac.khole = stats.location
            
        # 生成文件名的时间部分
        stats = trace.stats
        year = stats.starttime.year
        month = stats.starttime.month
        day = stats.starttime.day
        date = UTCDateTime(year, month, day, 0, 0, 0)
        ss = stats.starttime - date  # 当天开始的秒数

        # 生成SAC文件名
        fname = f"{year:04d}_{month:02d}_{day:02d}_{ss:.2f}_{stats.network}_{stats.station}_{stats.channel}.SAC"

        # 写入SAC文件
        try:
            trace.write(os.path.join(fdir, fname), format='SAC')
        except Exception as e:
            print(f"警告: 写入SAC文件失败: {fname}, 错误: {e}")
            continue

        # 保存台站信息到字符串
        try:
            info_line = f"{stats.sac.stlo} {stats.sac.stla} {stats.network} {stats.station} {stats.channel[:-1]}Z {stats.sac.stel}\n"
            if info_line not in stationinfo:
                stationinfo += info_line
        except Exception as e:
            print(f"警告: 提取台站信息失败: {e}")
            continue
        
        if plot:
            if stats.channel.endswith('Z'):
                data = trace.data
                data = data/max(abs(data)) * amp
                
                plt.plot(lag_time,data+dis,lw=0.3,c='k')
    
    if plot :
        
        # 设置坐标范围
        plt.xlim(-10, 60)
        plt.ylim(0, 120+amp)
        
        # 设置坐标轴标题
        plt.xlabel('Time after earthquake / s')
        plt.ylabel('Distance / km')

        fig_dir = os.path.join("./Data", catalog['cata_id'],"Figure")
        os.makedirs(fig_dir, exist_ok=True)
        fig_name = os.path.join(fig_dir,"Wave")
        plt.savefig(fig_name)
        
        
    # 保存台站信息文件
    dirsta = os.path.join("./Data", catalog['cata_id'], "stations.dat")
    try:
        with open(dirsta, 'w') as f:
            f.write(stationinfo)
    except Exception as e:
        print(f"警告: 保存台站信息文件失败: {e}")
    
    
    
if __name__ == "__main__":
    # 地震三要素，注意发震时刻秒数后面要保留（至少一位）小数
    catalog ={'cata_id':'SD.202603292306.0001',
              'ori_time':'2026-03-29 23:06:21.80',
              'epi_lat':36.44,
              'epi_lon':117.24,
              'magnitude':1.6,
              'foc_depth':10,
              'loc_name':'山东济南市历城区'}
    
    # 事件波形文件（SAC格式）存放路径
    dir_sac = "../Data/Events/SD.202603292306.0001.sac"
    
    
    pre_wave(catalog=catalog,dir_sac=dir_sac)









    