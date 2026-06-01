#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Jan 13 14:23:16 2026

@author: daizh
"""

import os
import sys
import time 

# 获取当前文件所在路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from source.api import *
from source.picker import *
from source.REAL import *
from source.POI import run_poi
from source.meca import clc_meca 
from source.pre_wave import pre_wave
from source.plot_meca import plot_meca 
from source.plot_wave import plot_wave 

def mecaflow( catalog=None, dir_sac=None ):
    
    
    """
    地震机制解分析流程主函数。

    该函数按顺序执行以下步骤：
    1. 下载波形数据
    2. 生成PhaseNet输入文件
    3. 运行PhaseNet进行P/S波初至拾取
    4. 分离P波和S波到时
    5. 转换拾取结果为实际到时
    6. 运行震相重新定位
    7. 创建震相文件
    8. 运行POI（震源机制反演）
    9. 计算震源机制解

    Parameters:
    -----------
    catalog : dict
        地震目录信息字典，需包含cata_id、ori_time、epi_lat、epi_lon等键
    dir_sac : str
        sac文件存放路径
    """
    
    # 记录总开始时间
    total_start_time = time.time()
    
    ''' ---------- 下载地震波形数据 ---------- '''
    print()
    # 记录阶段开始时间
    step_start = time.time()
    
    # 下载波形
    pre_wave(catalog=catalog,dir_sac=dir_sac, max_dis=120)
    
    step_time = time.time() - step_start
    print(f"地震波形数据预处理耗时: {step_time:.2f}秒")
    ''' ------------------------------------ '''
    
    
    ''' ---------- P/S 震相到时拾取 ---------- '''
    print()
    # 记录阶段开始时间
    step_start = time.time()
    
    # 创建PhaseNet输入文件，波形列表文件
    fname_phasenet(cata_id=catalog["cata_id"])

    # 运行PhaseNet进行地震相位拾取
    # run_phasenet(
    #             cata_id=catalog["cata_id"],
    #             min_p_prob=0.3,
    #             min_s_prob=0.3 
    #             )

    # 分离P波和S波到时
    seperate_p_s(
                cata_id=catalog["cata_id"],
                samplingrate=0.01,
                min_p_prob=0.4,
                min_s_prob=0.4,
                )

    step_time = time.time() - step_start
    print(f"P/S 震相到时拾取耗时: {step_time:.2f}秒")
    ''' ------------------------------------ '''
    

    ''' ---------- 震相关联与地震定位 ---------- '''
    print()
    # 记录阶段开始时间
    step_start = time.time()
    
    # 转换拾取结果为实际到时
    # pick2real(cata_id=catalog["cata_id"])

    # REAL震相关联与地震定位 
    run_real(
            cata_id=catalog["cata_id"],
            ori_time=catalog["ori_time"],
            epi_lat=catalog["epi_lat"],
            epi_lon=catalog["epi_lon"],
            )
    
    # 创建震相文件
    creat_phase(catalog=catalog)
    
    # 绘制事件波形图
    plot_wave(catalog=catalog)
    
    step_time = time.time() - step_start
    print(f"震相关联与地震定位耗时: {step_time:.2f}秒")
    ''' ------------------------------------ '''
    
    
    ''' ---------- P波初动极性拾取 ---------- '''
    print()
    # 记录阶段开始时间
    step_start = time.time()
    
    # P波初动极性拾取
    run_poi(cata_id=catalog["cata_id"])
    
    step_time = time.time() - step_start
    print(f"P波初动极性拾取耗时: {step_time:.2f}秒")
    ''' ------------------------------------ '''
    

    ''' ---------- 震源机制解反演 ---------- '''
    print()
    # 记录阶段开始时间
    step_start = time.time()
    
    # 计算震源机制解
    clc_meca(catalog=catalog)
    
    step_time = time.time() - step_start
    print(f"震源机制解反演耗时: {step_time:.2f}秒")
    ''' ------------------------------------ '''
    
    
    ''' ---------- 震源机制解绘图与发布 ---------- '''
    print()
    # 记录阶段开始时间
    step_start = time.time()
    # 震源机制解绘图及微信发布
    plot_meca(catalog=catalog)
    
    
    step_time = time.time() - step_start
    print(f"震源机制解绘图与发布耗时: {step_time:.2f}秒")
    ''' ------------------------------------ '''
    
    totalp_time = time.time() - total_start_time
    print(f"全流程耗时: {totalp_time:.2f}秒")
    
    
    
if __name__ == "__main__":
    
    # 地震三要素，注意发震时刻秒数后面要保留（至少一位）小数
    catalog ={'cata_id':'HA.202604231518.0001',
              'ori_time':'2026-04-23 15:18:34.80',
              'epi_lat':36.03,
              'epi_lon':113.96,
              'magnitude':2.9,
              'foc_depth':10,
              'loc_name':'河南安阳市林州市'}
    
    # 事件波形文件（SAC格式）存放路径
    dir_sac = "./Data/HA.202604231518.0001.sac"
    
    # 反演流程
    mecaflow(catalog=catalog, dir_sac=dir_sac)