#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Jan 21 08:33:37 2026

@author: daizh
"""
import os
import sys
import numpy as np
import matplotlib.pyplot as plt
from obspy.core import AttribDict
from obspy import read, UTCDateTime
from datetime import datetime, timedelta
from obspy.geodetics import gps2dist_azimuth

# 获取当前文件所在路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from api import read_station_info,filter_stations
from JopensAws import JopensAws


def download_wave(catalog=None, tb=30, ta=180, max_dis=120,
                  jopens_ip=None, jopens_user=None, jopens_pwd=None,
                  eqim_ip=None, eqim_user=None, eqim_pwd=None,
                  plot=True):
    """
    下载地震波形数据并转换为SAC格式
    
    参数:
        catalog: 地震目录信息字典
        tb: 截取开始时间相对于发震时间的偏移（秒，负数表示震前）
        ta: 截取结束时间相对于发震时间的偏移（秒，正数表示震后）
        max_dis: 最大震中距筛选阈值（km）
        jopens_ip: Jopens数据库IP地址
        jopens_user: Jopens数据库用户名
        jopens_pwd: Jopens数据库密码
        eqim_ip: EQIM数据库IP地址
        eqim_user: EQIM数据库用户名
        eqim_pwd: EQIM数据库密码
        plot: 是否绘图
    """
    amp = 5.0
    
    print("*" * 25 + " [1/6] 下载地震波形数据 " + "*" * 25)
    # print("正在下载地震波形数据:")
    # print("-" * 75)
    
    # 从catalog中提取地震参数
    ori_time = catalog['ori_time']
    lon = catalog['epi_lon']
    lat = catalog['epi_lat']
    mag = catalog['magnitude']
    loc = catalog['loc_name']
    
    print("-" * 65)
    print(f"  {ori_time} {lat:.2f} {lon:.2f} {mag:.1f} {loc}")
    print("-" * 65)
    
    # 从数据库读取台站信息
    station_info = read_station_info(host=jopens_ip,
                                     user=jopens_user,
                                     password=jopens_pwd
                                    )
    
    # 检查台站信息是否读取成功
    if station_info is None or station_info.empty:
        print("错误: 无法读取台站信息，请检查数据库连接参数")
        sys.exit(1)
    
    # 创建Jopens数据下载客户端
    try:
        jopens_aws = JopensAws(base_url=f"http://{jopens_ip}:8080")
    except Exception as e:
        print(f"错误: 创建JopensAws客户端失败: {e}")
        sys.exit(1)
        
    # 获取可用台站列表并筛选
    try:
        stations = jopens_aws.menu()
    except Exception as e:
        print(f"错误: 获取台站列表失败: {e}")
        sys.exit(1)
    stations = filter_stations(stations)
    stations.sort()  # 按字母顺序排序
    
    # 设置波形截取时间窗
    try:
        ori_time_dt = datetime.strptime(ori_time, "%Y-%m-%d %H:%M:%S.%f")
    except ValueError as e:
        print(f"错误: 时间格式解析失败: {e}")
        print(f"时间字符串: {ori_time}")
        sys.exit(1)
    beg = ori_time_dt - timedelta(seconds=120)  # 震前120秒开始
    beg = beg.strftime("%Y-%m-%d %H:%M:%S")
    end = ori_time_dt + timedelta(seconds=360)  # 震后360秒结束
    end = end.strftime("%Y-%m-%d %H:%M:%S")
    
    # 临时目录
    temp_dir = "temp"
    
    # 下载波形数据到临时文件
    try:
        jopens_aws.pwfw(
            beg=beg,
            end=end,
            stations=stations,
            output_dir=temp_dir,
            fname=f"{catalog['cata_id']}.mseed"
        )
    except Exception as e:
        print(f"错误: 下载波形数据失败: {e}")
        sys.exit(1)
        
    # 获取震中位置
    lon0 = catalog['epi_lon']
    lat0 = catalog['epi_lat']
    
    # 检查下载的文件是否存在
    fmseed = f"./{temp_dir}/{catalog['cata_id']}.mseed"
    if not os.path.exists(fmseed):
        print(f"错误: 下载的波形文件不存在: {fmseed}")
        sys.exit(1)
        
    # 读取下载的波形数据
    try:
        stream = read(fmseed, format='MSEED')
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
            
        # 检查数据点数是否完整
        # npts_theory = (ta + tb) * stats.sampling_rate + 1  # 理论采样点数
        # if abs(stats.npts - npts_theory) > 10:  # 允许10个采样点的误差
        #     continue
            
        # 从台站信息中查找对应台站
        info = station_info[(station_info['Sta_code'] == stats.station) & 
                            (station_info['Net_code'] == stats.network)]
        
        # 未找到对应台站信息
        if info.shape[0] == 0:  
            continue
        
        if stats.sampling_rate!=100:
            trace.resample(100)
            
        # 获取台站坐标
        lon1 = info['Sta_lon'].values[0]
        lat1 = info['Sta_lat'].values[0]
            
        # 计算震中距和方位角
        dis, azi, bazi = gps2dist_azimuth(lat0, lon0, lat1, lon1)
        dis /= 1000.0  # 转换为km

        # 筛选震中距
        if dis > max_dis:
            continue
        
        # 初始化SAC头段
        if not hasattr(trace, 'stats.sac'):
            trace.stats.sac = AttribDict()
            
        # 调整时间为北京时间（UTC+8）
        trace.stats.starttime += 28800
        
        # 设置地震信息到SAC头段
        trace.stats.sac.nzyear = ori_time_dt.year
        trace.stats.sac.nzjday = ori_time_dt.timetuple().tm_yday  # 年积日
        trace.stats.sac.nzhour = ori_time_dt.hour
        trace.stats.sac.nzmin = ori_time_dt.minute
        trace.stats.sac.nzsec = ori_time_dt.second
        trace.stats.sac.nzmsec = ori_time_dt.microsecond / 1000
        trace.stats.sac.evla = lat0  # 震中纬度
        trace.stats.sac.evlo = lon0  # 震中经度
        trace.stats.sac.evdp = catalog['foc_depth']  # 震源深度
        trace.stats.sac.mag = catalog['magnitude']  # 震级
        
        # 设置台站信息
        trace.stats.sac.stla = lat1  # 台站纬度
        trace.stats.sac.stlo = lon1  # 台站经度
        trace.stats.sac.stel = info['Sta_elev'].values[0]  # 台站高程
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
        
    # 清理临时文件
    try:
        os.remove(fmseed)
    except Exception as e:
        print(f"警告: 删除临时文件失败: {e}")

    print(f"波形数据已保存到: {fdir}")
    # print("*" * 75)