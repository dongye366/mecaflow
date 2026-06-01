#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jan 15 19:31:48 2026

@author: daizh
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jan 15 19:31:48 2026

@author: daizh
"""

import os
import sys
import shutil
import subprocess
import pandas as pd

try:
    from skhash_input import mk_input_skhash, creat_control_skhash
except ImportError as e:
    print(f"错误: 导入skhash_input模块失败: {e}")
    sys.exit(1)


def clc_meca(catalog=None):
    """
    计算地震震源机制解的主函数
    
    参数:
    ----------
    catalog : dict
        地震目录信息字典
    
    返回:
    -------
    None
    """
    
    print("*" * 26 + " [5/6] 震源机制解反演 " + "*" * 26)
    
    print("正在进行震源机制解反演...")
    # print("-" * 70)
    
    # 参数验证
    if not catalog:
        print("错误: catalog参数为空")
        sys.exit(1)
    
    required_keys = ['cata_id']
    for key in required_keys:
        if key not in catalog:
            print(f"错误: catalog中缺少必要的键 '{key}'")
            sys.exit(1)
    
    cata_id = catalog['cata_id']
    
    # 创建SKHASH输入数据
    try:
        mk_input_skhash(catalog=catalog)
    except SystemExit:
        # 如果mk_input_skhash已经调用了sys.exit，直接传播退出状态
        raise
    except Exception as e:
        print(f"错误: 创建SKHASH输入数据时发生异常: {e}")
        sys.exit(1)
    
    # 创建SKHASH控制文件
    # print("创建SKHASH控制文件...")
    try:
        creat_control_skhash(cata_id=cata_id)
    except SystemExit:
        raise
    except Exception as e:
        print(f"错误: 创建SKHASH控制文件时发生异常: {e}")
        sys.exit(1)
    
    # 检查SKHASH脚本是否存在
    skhash_script = "./source/SKHASH.py"
    if not os.path.exists(skhash_script):
        print(f"错误: SKHASH脚本不存在: {skhash_script}")
        sys.exit(1)
        
    # 检查控制文件是否存在
    control_file = f"./Data/{cata_id}/SKHASH/Input/control.txt"
    if not os.path.exists(control_file):
        print(f"错误: 控制文件创建失败，文件不存在: {control_file}")
        sys.exit(1)
    
    # 运行SKHASH
    command = f"python {skhash_script} {control_file}"
    try:
        # 使用subprocess运行命令，捕获输出
        process = subprocess.Popen(
            command,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True
        )
        
        # # 实时输出命令执行信息
        # for line in process.stdout:
        #     print(f"SKHASH: {line.strip()}")
            
        # 等待命令执行完成
        process.wait()
        
        # 检查命令执行结果
        if process.returncode != 0:
            print(f"错误: SKHASH运行失败，返回码: {process.returncode}")
            sys.exit(1)
        
    except FileNotFoundError:
        print("错误: 找不到python命令")
        sys.exit(1)
    except Exception as e:
        print(f"错误: 运行SKHASH模型时发生异常: {e}")
        sys.exit(1)
    
    # 检查并读取SKHASH输出文件
    output_file = f"./Data/{cata_id}/SKHASH/Output/out.txt"
    if not os.path.exists(output_file):
        print(f"错误: SKHASH输出文件不存在: {output_file}")
        sys.exit(1)
        
    try:
        # 读取CSV文件
        meca = pd.read_csv(output_file, sep=',', header=0)
        
        if meca.empty:
            print("错误: SKHASH输出文件为空")
            sys.exit(1)
        
    except Exception as e:
        print(f"错误: 读取SKHASH输出文件失败: {e}")
        sys.exit(1)
    
    # 创建dsretc输入文件
    dsretc_in = f"./Data/{cata_id}/SKHASH/Output/dsretc.in"
    
    try:
        # 检查必要的列是否存在
        required_columns = ['event_id', 'dip', 'strike', 'rake']
        for col in required_columns:
            if col not in meca.columns:
                print(f"错误: SKHASH输出文件中缺少必要的列 '{col}'")
                sys.exit(1)
        
        # 生成输入字符串
        instr = ''
        for i in meca.index:
            instr += f'{meca["event_id"][i]}\nY\n{meca["dip"][i]},{meca["strike"][i]},{meca["rake"][i]}\n'
            
            if i == max(meca.index):
                instr += 'N\n'
            else:
                instr += 'Y\nN\n'
        
        # 写入文件
        with open(dsretc_in, 'w') as f:
            f.write(instr)
        
    except Exception as e:
        print(f"错误: 创建dsretc输入文件失败: {e}")
        sys.exit(1)
    
    # 检查dsretc是否可用
    try:
        check_process = subprocess.run(
            ["which", "dsretc"],
            capture_output=True,
            text=True
        )
        
        if check_process.returncode != 0:
            print("错误: 未找到dsretc命令")
            print("请确保dsretc已正确安装并添加到系统PATH中")
            sys.exit(1)
    except Exception as e:
        print(f"错误: 检查dsretc命令失败: {e}")
        sys.exit(1)
    
    # 运行dsretc
    try:
        command = f"dsretc < {dsretc_in}"
        
        process = subprocess.Popen(
            command,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True
        )
        
        stdout, stderr = process.communicate()
        
        if process.returncode != 0:
            print(f"错误: dsretc运行失败，返回码: {process.returncode}")
            if stderr:
                print(f"错误输出: {stderr}")
            sys.exit(1)
        
        # if stdout:
        #     print("dsretc输出:")
        #     for line in stdout.strip().split('\n'):
        #         print(f"  {line}")
        
        # if stderr:
        #     print("dsretc警告:")
        #     for line in stderr.strip().split('\n'):
        #         print(f"  {line}")
        
    except Exception as e:
        print(f"错误: 运行dsretc时发生异常: {e}")
        sys.exit(1)
    
    # 移动输出文件
    output_file_name = "dsretc.lst"
    if os.path.exists(output_file_name):
        meca_output = f"./Data/{cata_id}/SKHASH/Output/meca.txt"
        try:
            # 确保输出目录存在
            output_dir = os.path.dirname(meca_output)
            os.makedirs(output_dir, exist_ok=True)
            os.rename(output_file_name, meca_output)

        except Exception as e:
            try:
                shutil.copy2(output_file_name, meca_output)
                os.remove(output_file_name)
            except Exception as e2:
                print(f"警告: 复制文件失败: {e2}")
    else:
        print(f"警告: dsretc输出文件不存在: {output_file_name}")
    
    # 输出最终信息
    print(f"地震震源机制解计算完成")
    print(f"震源机制解反演结果已保存到：./Data/{cata_id}/SKHASH/Output/")
