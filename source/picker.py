#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jan 27 10:20:16 2022

@author: daizh
"""
import os 
import sys
import glob
import shutil
import pandas as pd
import subprocess
from datetime import datetime
    
def run_phasenet(cata_id = None, 
                 min_p_prob=0.3, min_s_prob=0.3):
    '''
    运行PhaseNet模型拾取地震震相
    
    参数:
    ----------
    cata_id : string, 可选
        地震事件编码，默认为 "2020_02_18_61552.00"
    min_p_prob : float, 可选
        P波震相的最小概率阈值，默认为 0.3
    min_s_prob : float, 可选
        S波震相的最小概率阈值，默认为 0.3
    
    返回:
    -------
    bool: 运行是否成功
    '''
    

    print(f"PhaseNet正在拾取震相...")
    # print("-" * 60)

    # 检查必要参数
    if not cata_id:
        print("错误: cata_id参数为空")
        return False
    
    # 检查PhaseNet模型目录是否存在
    model_dir = "./src/PhaseNet/model/190703-214543"
    if not os.path.exists(model_dir):
        print(f"错误: PhaseNet模型目录不存在: {model_dir}")
        print("请确保已下载并解压PhaseNet模型到正确位置")
        sys.exit(1)
    
    # 创建PhaseNet输出目录
    result_dir = os.path.join("./Data", cata_id, "phasenet/result")
    try:
        os.makedirs(result_dir, exist_ok=True)
        # print(f"创建输出目录: {result_dir}")
    except Exception as e:
        print(f"错误: 创建输出目录失败: {result_dir}")
        print(f"错误详情: {e}")
        sys.exit(1)
        
    # 检查波形数据目录是否存在
    data_dir = os.path.join('./Data', cata_id, 'SAC')
    if not os.path.exists(data_dir):
        print(f"错误: 波形数据目录不存在: {data_dir}")
        print("请先运行download_wave函数下载波形数据")
        sys.exit(1)
    
    # 检查波形列表文件是否存在
    fdir = os.path.join("./Data", cata_id, "fname.csv")
    if not os.path.exists(fdir):
        print(f"错误: 波形列表文件不存在: {fdir}")
        print("请先运行fname_phasenet函数生成波形列表")
        sys.exit(1)
    
    # 运行PhaseNet模型进行震相拾取
    # print("正在运行PhaseNet模型进行震相拾取...")
    command = [ "python", "./src/PhaseNet/phasenet/predict.py",
                "--mode=pred",
                f"--model_dir={model_dir}",
                f"--data_dir={data_dir}",
                f"--data_list={fdir}",
                "--batch_size=10",
                "--mpd=20",
                f"--min_p_prob={min_p_prob}",
                f"--min_s_prob={min_s_prob}",
                "--format=sac",
                "--amplitude",
                f"--result_dir={result_dir}"]
    command_str = " ".join(command)
    # print(command_str)
    try:
        # 使用subprocess运行命令
        process = subprocess.Popen( command_str,
                                    shell=True,
                                    stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT,
                                    universal_newlines=True )
        
        # # 实时输出命令执行信息
        # for line in process.stdout:
        #     print(f"PhaseNet: {line.strip()}")
            
        # 等待命令执行完成
        process.wait()
        
        # 检查命令执行结果
        if process.returncode != 0:
            print(f"错误: PhaseNet模型运行失败，返回码: {process.returncode}")
            sys.exit(1)
        
        print(f"PhaseNet拾取震相完成")
        
    except FileNotFoundError:
        print("错误: 找不到python命令或PhaseNet脚本")
        print("请确保Python已正确安装且PhaseNet脚本路径正确")
        sys.exit(1)
    except Exception as e:
        print(f"错误: 运行PhaseNet模型时发生异常: {e}")
        sys.exit(1)
            

def seperate_p_s(cata_id = None, samplingrate=0.01, 
                 min_p_prob=0.3, min_s_prob=0.3):
    '''
    分离P波和S波拾取结果
    
    参数:
    ----------
    cata_id : string, 可选
        地震事件编码，默认为 "2020_02_18_61552.00"
    samplingrate : float, 可选
        波形采样间隔(秒)，默认为 0.01
    min_p_prob : float, 可选
        P波震相的最小概率阈值，默认为 0.3
    min_s_prob : float, 可选
        S波震相的最小概率阈值，默认为 0.3
    
    返回:
    -------
    None
    '''
    
    print(f"正在分离P波和S波拾取结果...")
    # print("-" * 60)

    # 检查必要参数
    if not cata_id:
        print("错误: cata_id参数为空")
        sys.exit(1)
    
    # 检查采样率参数
    if samplingrate <= 0:
        print(f"错误: 无效的采样率参数: {samplingrate}")
        sys.exit(1)
    

    # 创建拾取结果保存目录
    pick_dir = os.path.join("./Data", cata_id, "phasenet/picks")
    try:
        os.makedirs(pick_dir, exist_ok=True)
        # print(f"创建拾取结果目录: {pick_dir}")
    except Exception as e:
        print(f"错误: 创建拾取结果目录失败: {pick_dir}")
        print(f"错误详情: {e}")
    

    # 检查PhaseNet输出文件
    pickfile = os.path.join("./Data", cata_id, "phasenet/result", 'picks.csv')
    if not os.path.exists(pickfile):
        print(f"错误: PhaseNet输出文件不存在: {pickfile}")
        print("请先运行run_phasenet函数进行震相拾取")
        sys.exit(1)
    
    # 输出文件路径
    output_p = os.path.join(pick_dir, 'temp.p')
    output_s = os.path.join(pick_dir, 'temp.s')
    
    try:
        # 读取PhaseNet输出文件
        data = pd.read_csv(pickfile, delimiter="\t")
        # print(f"成功读取拾取数据，共 {len(data)} 条记录")
    except Exception as e:
        print(f"错误: 读取PhaseNet输出文件失败: {e}")
        sys.exit(1)
    
    try:
        # 打开输出文件
        with open(output_p, 'w') as f, open(output_s, 'w') as g:
            # 处理每条拾取记录
            for idx, row in data.iterrows():
                try:
                    # 解析文件名获取时间信息
                    filename = row['fname']
                    parts = filename.split('_')
                    
                    if len(parts) < 6:
                        print(f"警告: 文件名格式异常，跳过: {filename}")
                        continue
                    
                    year, mon, day, ss, net, name = parts[:6]
                    ss = float(ss)
                    
                    # 处理P波拾取
                    if pd.notna(row['p_idx']) and len(str(row['p_idx'])) > 2:
                        p_indices = str(row['p_idx'])[1:-1].split(',')
                        p_probs = str(row['p_prob'])[1:-1].split(',')
                        p_amps = str(row['p_amp'])[1:-1].split(',')
                        
                        # 确保所有列表长度一致
                        min_len = min(len(p_indices), len(p_probs), len(p_amps))
                        
                        for j in range(min_len):
                            try:
                                # 跳过空值
                                if not p_probs[j].strip():
                                    continue
                                    
                                prob = float(p_probs[j])
                                if prob >= min_p_prob:
                                    # 计算拾取时间
                                    tp = int(float(p_indices[j])) * samplingrate + ss
                                    
                                    # 估算振幅（Wood-Anderson响应近似）
                                    if j < len(p_amps) and p_amps[j].strip():
                                        amp = float(p_amps[j]) * 2080 * 20
                                    else:
                                        amp = 0.0
                                    
                                    # 写入P波拾取结果
                                    f.write(f"{year},{mon},{day},{net},{name},1,{tp},{prob},{amp}\n")
                            except (ValueError, IndexError) as e:
                                print(f"警告: 处理P波数据时出错 (行{idx}, 拾取{j}): {e}")
                                continue
                    
                    # 处理S波拾取
                    if pd.notna(row['s_idx']) and len(str(row['s_idx'])) > 2:
                        s_indices = str(row['s_idx'])[1:-1].split(',')
                        s_probs = str(row['s_prob'])[1:-1].split(',')
                        s_amps = str(row['s_amp'])[1:-1].split(',')
                        
                        # 确保所有列表长度一致
                        min_len = min(len(s_indices), len(s_probs), len(s_amps))
                        
                        for j in range(min_len):
                            try:
                                # 跳过空值
                                if not s_probs[j].strip():
                                    continue
                                    
                                prob = float(s_probs[j])
                                if prob >= min_s_prob:
                                    # 计算拾取时间
                                    ts = int(float(s_indices[j])) * samplingrate + ss
                                    
                                    # 估算振幅（Wood-Anderson响应近似）
                                    if j < len(s_amps) and s_amps[j].strip():
                                        amp = float(s_amps[j]) * 2080 * 20
                                    else:
                                        amp = 0.0
                                    
                                    # 写入S波拾取结果
                                    g.write(f"{year},{mon},{day},{net},{name},1,{ts},{prob},{amp}\n")
                            except (ValueError, IndexError) as e:
                                print(f"警告: 处理S波数据时出错 (行{idx}, 拾取{j}): {e}")
                                continue
                
                except Exception as e:
                    print(f"警告: 处理记录 {idx} 时出错: {e}")
                    continue
        
        print(f"P波震相数据已保存到: {output_p}")
        print(f"S波震相数据已保存到: {output_s}")
        
        # 清理可能存在的临时目录
        try:
            # 尝试删除可能由PhaseNet创建的临时目录
            potential_dirs = [f"{row['fname'].split('_')[0] + row['fname'].split('_')[1] + row['fname'].split('_')[2]}" 
                            for _, row in data.iterrows()]
            for dir_name in set(potential_dirs):
                if os.path.isdir(dir_name):
                    shutil.rmtree(dir_name)
                    print(f"清理临时目录: {dir_name}")
        except Exception as e:
            print(f"警告: 清理临时目录时出错: {e}")
        
    except Exception as e:
        print(f"错误: 处理拾取数据时发生异常: {e}")
        sys.exit(1)


def pick2real(cata_id = "2020_02_18_61552.00"):
    
    '''
    将拾取结果转换为REAL格式输入文件
    
    参数:
    ----------
    cata_id : string, 可选
        地震事件编码，默认为 "2020_02_18_61552.00"
    
    返回:
    -------
    None.

    '''
    
    print("*" * 24 + " [3/6] 震相关联与地震定位 " + "*" * 24)
    print(f"正在转换震相走时为REAL格式... ")
    # print("-" * 60)
    
    # 检查必要参数
    if not cata_id:
        print("错误: cata_id参数为空")
        sys.exit(1)
        
    # 检查拾取结果目录和文件
    pick_dir = os.path.join("./Data", cata_id, "phasenet/picks")
    p_file = os.path.join(pick_dir, 'temp.p')
    s_file = os.path.join(pick_dir, 'temp.s')
    
    if not os.path.exists(pick_dir):
        print(f"错误: 拾取结果目录不存在: {pick_dir}")
        print("请先运行seperate_p_s函数分离P/S波拾取结果")
        sys.exit(1)
    
    if not os.path.exists(p_file):
        print(f"错误: P波拾取文件不存在: {p_file}")
        sys.exit(1)
    
    if not os.path.exists(s_file):
        print(f"错误: S波拾取文件不存在: {s_file}")
        sys.exit(1)
    
    # 创建REAL格式输出目录
    real_dir = os.path.join("./Data", cata_id, "phasenet/REAL")
    try:
        os.makedirs(real_dir, exist_ok=True)
        # print(f"创建REAL输出目录: {real_dir}")
    except Exception as e:
        print(f"错误: 创建REAL输出目录失败: {e}")
        sys.exit(1)
        

    # 运行pick2real命令
    # print("运行pick2real命令...")
    try:
        # 使用subprocess运行命令
        result = subprocess.run(
            ["pick2real", f"-P{p_file}", f"-S{s_file}"],
            capture_output=True,
            text=True,
            check=True
        )
        
        if result.stdout:
            print(f"pick2real输出: {result.stdout.strip()}")
        if result.stderr:
            print(f"pick2real警告: {result.stderr.strip()}")
            
        # print("pick2real命令执行成功")
        
    except FileNotFoundError:
        print("错误: 找不到pick2real命令")
        print("请确保pick2real已正确安装且在系统PATH中")
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"错误: pick2real命令执行失败，返回码: {e.returncode}")
        print(f"错误输出: {e.stderr}")
        sys.exit(1)
    except Exception as e:
        print(f"错误: 运行pick2real时发生异常: {e}")
        sys.exit(1)
        
    try:
        # 查找当前目录下所有以20开头的文件夹
        folders = [f for f in glob.glob("./20*") if os.path.isdir(f)]
        
        if folders:
            for folder in folders:
                try:
                    # 获取文件夹名
                    folder_name = os.path.basename(folder.rstrip('/'))
                    target_path = os.path.join(real_dir, folder_name)
                    
                    # 如果目标位置已存在同名文件夹，可以选择处理方式
                    if os.path.exists(target_path):
                        # 删除已存在的文件夹
                        shutil.rmtree(target_path)

                    # 移动文件夹
                    shutil.move(folder, target_path)
                    print(f"结果已保存到{target_path}")
                except Exception as e:
                    print(f"移动 {folder} 失败: {e}")
    except Exception as e:
        print(f"错误: 移动REAL文件时发生异常: {e}")
        sys.exit(1)

