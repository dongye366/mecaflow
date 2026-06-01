#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Feb 28 11:45:12 2022

@author: daizh
"""

import os
import sys
import shutil
import glob
import subprocess
from datetime import datetime

def run_real(cata_id=None,
             ori_time=None,
             epi_lat=None, 
             epi_lon=None):
    '''
    运行REAL程序进行地震事件关联与定位
    
    参数:
    ----------
    cata_id : string, 可选
        地震事件编码
    ori_time : string, 可选
        发震时间，格式: "YYYY-MM-DD HH:MM:SS.ssssss"
    epi_lat : float, 可选
        震中纬度
    epi_lon : float, 可选
        震中经度
    
    返回:
    -------
    None.

    '''
    
    # print("=" * 75)
    print("正在进行震相关联与地震定位...")
    # print("-" * 65)
    
    # 参数验证
    if not cata_id:
        print("错误: cata_id参数为空")
        sys.exit(1)
    
    if not ori_time:
        print("错误: ori_time参数为空")
        sys.exit(1)
    
    if epi_lat is None or epi_lon is None:
        print("错误: epi_lat或epi_lon参数为空")
        sys.exit(1)
    
    # 创建REAL输出目录
    cata_dir = os.path.join("./Data", cata_id, "REAL")
    try:
        if os.path.exists(cata_dir):
            shutil.rmtree(cata_dir)
        os.makedirs(cata_dir, exist_ok=True)
    except Exception as e:
        print(f"错误: 创建REAL输出目录失败: {e}")
        sys.exit(1)
        
    # 检查REAL输入数据目录
    real_dir = os.path.join("./Data", cata_id, "phasenet/REAL")
    if not os.path.exists(real_dir):
        print(f"错误: REAL输入数据目录不存在: {real_dir}")
        print("请先运行pick2real函数生成REAL输入数据")
        sys.exit(1)
        
    # 验证时间格式
    try:
        ori_time_dt = datetime.strptime(ori_time, "%Y-%m-%d %H:%M:%S.%f")
        year = ori_time_dt.year
        month = ori_time_dt.month
        day = ori_time_dt.day
    except ValueError as e:
        print(f"错误: 时间格式解析失败: {e}")
        print(f"请使用格式: 'YYYY-MM-DD HH:MM:SS.ssssss'")
        sys.exit(1)
        
    # 检查台站文件
    stations_file = os.path.join("./Data", cata_id, "stations.dat")
    if not os.path.exists(stations_file):
        print(f"错误: 台站文件不存在: {stations_file}")
        print("请先运行download_wave函数生成台站文件")
        sys.exit(1)
        
    # 检查REAL脚本模板
    real_template = "./source/runREAL.pl"
    if not os.path.exists(real_template):
        print(f"错误: REAL脚本模板不存在: {real_template}")
        sys.exit(1)
    
    
    try:
        # 读取并修改REAL脚本模板
        result = ""
        with open(real_template, "r") as openfile:
            for line in openfile:
                # 替换年份
                if line.startswith("$year0"):
                    line = f'$year0 = "{year}";\n'
                
                # 替换月份
                elif line.startswith("$month0"):
                    line = f'$month0 = "{month:02d}";\n'
                
                # 替换日期
                elif line.startswith("$day0"):
                    line = f'$day0 = "{day:02d}";\n'
                
                # 替换台站文件路径
                elif '$station = "./Data/stations.dat"' in line:
                    line = f'$station = "./Data/{cata_id}/stations.dat";\n'
                
                # 替换数据目录
                elif '$dir = "./Data/phasenet/REAL/$year$month$day";' in line:
                    line = f'    $dir = "{real_dir}/$year$month$day";\n'
                
                # 替换输出目录
                elif '$D = "$year/$month/$day' in line:
                    line = f'    $D = "$year/$month/$day/{epi_lat:.2f}";\n'
                
                # 替换网格参数
                elif '# large grid size' in line:
                    line = f'    $R = "0.2/10/0.05/2/4/360/3/{epi_lat:.2f}/{epi_lon:.2f}";\n'
                
                result += line
    except Exception as e:
        print(f"错误: 读取/修改REAL脚本模板失败: {e}")
        sys.exit(1)
    
    # 创建临时目录
    temp_dir = "./temp"
    try:
        os.makedirs(temp_dir, exist_ok=True)
    except Exception as e:
        print(f"错误: 创建临时目录失败: {e}")
        
    # 保存临时脚本文件
    temp_script = os.path.join(temp_dir, "temp.pl")
    try:
        with open(temp_script, "w") as openfile:
            openfile.write(result)
    except Exception as e:
        print(f"错误: 保存临时脚本失败: {e}")
        sys.exit(1)

    # 检查Perl是否可用
    try:
        perl_check = subprocess.run(["perl", "--version"], 
                                    capture_output=True, 
                                    text=True, 
                                    check=True)
    except FileNotFoundError:
        print("错误: 未找到Perl解释器")
        print("请确保Perl已正确安装并添加到系统PATH中")
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"错误: Perl环境检查失败: {e}")
        sys.exit(1)
    
    # 运行REAL脚本
    # print("正在运行REAL ...")
    try:
        # 运行REAL脚本，参数"1"表示使用大网格
        real_process = subprocess.run(
            ["perl", temp_script, "1"],
            capture_output=True,
            text=True,
            check=True
        )
        
        # # 输出REAL运行信息
        # if real_process.stdout:
        #     print("REAL输出:")
        #     for line in real_process.stdout.strip().split('\n'):
        #         print(f"  {line}")
        
        # if real_process.stderr:
        #     print("REAL警告/错误:")
        #     for line in real_process.stderr.strip().split('\n'):
        #         print(f"  {line}")
        
        # print("REAL执行成功")
        
    except subprocess.CalledProcessError as e:
        print(f"错误: REAL脚本执行失败，返回码: {e.returncode}")
        print(f"错误输出: {e.stderr}")
        sys.exit(1)
    except Exception as e:
        print(f"错误: 运行REAL脚本时发生异常: {e}")
        sys.exit(1)

    # 要移动的文件模式
    file_patterns = [
        "catalog*",
        "phase*",
        f"{year:04d}{month:02d}{day:02d}.*"
    ]
    
    for pattern in file_patterns:
        try:
            # 查找匹配的文件
            files = glob.glob(pattern)
            for file in files:
                if os.path.isfile(file):
                    try:
                        shutil.move(file, cata_dir)
                    except Exception as e:
                        print(f"警告: 移动文件失败 {file}: {e}")
        except Exception as e:
            print(f"警告: 查找文件失败 ({pattern}): {e}")
    
    # 清理临时文件
    try:
        if os.path.exists(temp_script):
            os.remove(temp_script)
    except Exception as e:
        print(f"警告: 清理临时文件失败: {e}")
    
    print(f"震相关联与地震定位完成,结果已保存到{cata_dir}")
