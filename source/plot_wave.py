#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Jan 21 11:41:47 2026

@author: daizh
"""

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from obspy import read, UTCDateTime

def plot_wave(catalog=None, ta=60., tb=10., amp=5):
    
    """
    功能：绘制按震中距排列的地震波形图
    ------
    参数说明：
      catalog: 地震目录信息字典，包含震源参数和文件路径
      ta: 震后波形截取长度（秒），默认60秒
      tb: 震前波形截取长度（秒），默认10秒
      amp: 波形放大系数，用于调整波形显示幅度，默认5
    ------
    返回值：无
    """
    
    plt.rcParams['font.sans-serif'] = ['Times New Roman', 'DejaVu Serif', 'serif']
    plt.rcParams['font.family'] = 'serif'  # 使用衬线字体
    plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题
    
    print("正在绘制事件波形...")
    
    # 地震发震时间,将字符串格式的发震时间转换为UTCDateTime对象，便于后续时间计算
    ori_time = UTCDateTime(catalog["ori_time"])
    # 时间采样点,用于波形图的x轴坐标
    lag_time = np.arange((tb+ta)*100+1)*0.01 - tb

    # 震相报告文件
    fphase = os.path.join("./Data",catalog["cata_id"],"phase/phase.dat")
    if not os.path.exists(fphase):
        print(f"警告：震相报告文件不存在 - {fphase}")
        return None

    # 波形文件路径
    sac_dir = os.path.join("./Data",catalog["cata_id"],"SAC")
    if not os.path.exists(sac_dir):
        print(f"警告：SAC波形文件目录不存在 - {sac_dir}")
        return None
    
    # 读取震相报告
    phase = pd.read_csv(fphase, skiprows=1, sep=",",names=["sta","pt","st"])
    # 检查是否有台站数据
    if len(phase) == 0:
        print("警告：震相报告中无台站数据")
        return None
    
    # 新建画布
    plt.figure(figsize=(6, 5))
    
    # 逐台站循环
    for i in phase.index:
        # 提取台站代码,用于匹配SAC文件名
        net_sta = phase['sta'][i].replace(".","_")
        # 读取台站波形
        fsac = os.path.join(sac_dir,f"*_{net_sta}_*Z.SAC")
        try:
            # 使用obspy的read函数读取SAC文件
            trace = read(fsac,starttime=ori_time-tb, endtime=ori_time+ta)[0]
        except Exception as e:
            print(f"警告：无法读取台站{net_sta}的波形文件 - {e}")
            continue
        
        # 波形裁剪
        # trace.trim(starttime=ori_time-tb, endtime=ori_time+ta )

        # 波形预处理
        trace.detrend(type='demean') # 去除均值       
        trace.detrend(type='linear') # 去除线性趋势
        trace.normalize() # 振幅归一化
        # 带通滤波
        trace.filter('bandpass', 
                      freqmin=0.5,  # 低频截止
                      freqmax=20,   # 高频截止
                      corners=2,    # 滤波器阶数
                      zerophase=True)
        
        # 提取震中距
        dis = trace.stats.sac.dist
        # 绘制波形
        plt.plot(lag_time,trace.data*amp+dis,lw=0.3,c='k')
    
        
    # 设置坐标范围
    plt.xlim(-tb, ta)
    plt.ylim(0, 120+amp)
        
    # 设置坐标轴标题
    plt.xlabel('Time after earthquake (s)', fontsize=12, fontname='Times New Roman')
    plt.ylabel('Distance (km)', fontsize=12, fontname='Times New Roman')
    # 设置坐标轴刻度字体
    plt.xticks(fontsize=10, fontname='Times New Roman')
    plt.yticks(fontsize=10, fontname='Times New Roman')
    
    # 创建图形保存目录
    fig_dir = os.path.join("./Data", catalog['cata_id'],"Figure")
    os.makedirs(fig_dir, exist_ok=True)
    # 构建图形文件完整路径
    fig_name = os.path.join(fig_dir,"Wave.png")
    # 保存图片时调整边界
    plt.savefig(fig_name, dpi=500, bbox_inches='tight', pad_inches=0.05)
    # 关闭图形以释放内存
    plt.close()
    
    print(f"波形图保存已保存至：{fig_name}")
    
if __name__ == "__main__":
    catalog ={'cata_id':'SD.20260119113559.270',
              'ori_time':'2026-01-19 11:32:53.100',
              'epi_lat':36.53,
              'epi_lon':118.43,
              'magnitude':2.4,
              'foc_depth':10,
              'loc_name':'山东潍坊市青州市'}
    plot_wave(catalog=catalog,amp=6)