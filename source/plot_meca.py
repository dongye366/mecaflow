#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jan 16 13:51:42 2026

@author: daizh
"""

import os
import sys
import subprocess
import pandas as pd
from datetime import datetime 
# 获取当前文件所在路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)
from Wechat import WeChat
from meca_message import meca_message

def plot_meca(catalog=None):
    """
    绘制震源机制解图的主函数
    
    参数:
        catalog: 包含地震信息的字典，必须包含以下键:
            - epi_lon: 震中经度
            - epi_lat: 震中纬度  
            - cata_id: 地震目录ID
            - foc_depth: 震源深度
            
    返回:
        bool: 绘图是否成功
    """

    print("*" * 23 + " [6/6] 震源机制解绘图与发布 " + "*" * 23)
    print("正在整理震源机制解反演结果")
    # 参数校验
    if catalog is None:
        print("错误：地震目录数据为空")
        return False
    
    # 验证必要的字段
    required_keys = ['epi_lon', 'epi_lat', 'cata_id', 'foc_depth']
    for key in required_keys:
        if key not in catalog:
            print(f"错误：地震目录缺少必要字段: {key}")
            return False
    
    try:
        lon = float(catalog["epi_lon"])
        lat = float(catalog["epi_lat"])
        cata_id = str(catalog["cata_id"])
        foc_depth = float(catalog["foc_depth"])
        magnitude = float(catalog["magnitude"])
        loc_name = catalog['loc_name']
        
    except (ValueError, TypeError) as e:
        print(f"错误：地震目录数据格式不正确: {e}")
        return False
    
    # 提取震源机制解反演结果
    meca = meca_message(catalog=catalog)
    
    if meca == None:
        return None
    
    # 生成震源机制解字符串
    meca_str = ""
    para_str = ""
    try:
        y = 34.5
        for i in meca:
            y -= 1.5
            # 获取震源机制解参数
            strike = float(meca[i]["a"]["strike"])
            dip = float(meca[i]["a"]["dip"])
            rake = float(meca[i]["a"]["rake"])

            strike1 = float(meca[i]["b"]["strike"])
            dip1 = float(meca[i]["b"]["dip"])
            rake1 = float(meca[i]["b"]["rake"])
            
            p_trend = float(meca[i]["p_trend"])
            t_trend = float(meca[i]["t_trend"])
            p_plunge = float(meca[i]["p_plunge"])
            t_plunge = float(meca[i]["t_plunge"])
            
            quality = str(meca[i]["quality"])
            
            # 计算位置偏移，避免震源机制解图标重叠
            # m: 行索引，n: 列索引
            m = i // 2
            n = i % 2
            
            # GMT meca格式: lon lat depth strike dip rake magnitude offset_lon offset_lat quality
            meca_str += (f"{lon:.2f} {lat:.2f} {foc_depth} {strike} {dip} {rake} 3.0 "
                        f"{lon-0.1+n*0.2:.2f} {lat+0.1-m*0.2:.2f} {quality}\n")
            para_str += (f"47.5 {y} {strike:.2f}\n"
                         f"52.5 {y} {dip:.2f}\n"
                         f"57.5 {y} {rake:.2f}\n"
                         f"62.5 {y} {strike1:.2f}\n"
                         f"67.5 {y} {dip1:.2f}\n"
                         f"72.5 {y} {rake1:.2f}\n"
                         f"77.5 {y} {p_trend:.2f}\n"
                         f"82.5 {y} {p_plunge:.2f}\n"
                         f"87.5 {y} {t_trend:.2f}\n"
                         f"92.5 {y} {t_plunge:.2f}\n"
                         f"97.5 {y} {quality}\n"
                         )

    except Exception as e:
        print(f"错误：生成震源机制解字符串时发生错误: {e}")
        return False
    
    # 写入震源机制解文件
    try:
        fmeca = os.path.join("./Data", cata_id, f"SKHASH/Output/focal_mechanism.txt")
        os.makedirs(os.path.dirname(fmeca), exist_ok=True)  # 确保目录存在
        with open(fmeca, "w", encoding='utf-8') as f:
            f.write(meca_str)
        
        os.makedirs("./temp", exist_ok=True) 
        with open("./temp/parameter.txt", "w", encoding='utf-8') as f:
            f.write(para_str)
            
        # print(f"震源机制解文件已生成: {fmeca}")
    except IOError as e:
        print(f"错误：写入震源机制解文件失败: {e}")
        return False
    
    
    # print("正在创建绘图GMT脚本...")
    # 生成GMT绘图脚本
    try:
        # 设置输出目录
        fig_dir = os.path.join("./Data", cata_id, "SKHASH/Output")
        os.makedirs(fig_dir, exist_ok=True)  # 确保目录存在
        
        # 读取模板脚本
        template_script = "./source/plot_meca.sh"
        if not os.path.exists(template_script):
            print(f"错误：GMT脚本模板不存在: {template_script}")
            return False
            
        with open(template_script, "r", encoding='utf-8') as f:
            script_lines = f.readlines()
        
        # 替换模板参数
        modified_lines = []
        for line in script_lines:

            if line.startswith("gmt begin"):
                line = line.replace("{save}", os.path.join(fig_dir,"Meca"))
            
            elif line.startswith("echo 52.5 45  {title}"):
                title = f"{loc_name}@%6%M@%%@%4%{magnitude:.1f}@%%地震震源机制解"
                line = line.replace("{title}", title)
                
            elif "{y}" in line:
                line = line.replace("{y}", f"{y-1:.1f}")
                
            elif "{fig_wave}" in line:
                line = line.replace("{fig_wave}", os.path.join("./Data", cata_id,"Figure/Wave.png"))
            
            elif "{ori_time}" in line:
                line = line.replace("{ori_time}", catalog['ori_time'])
                
            elif line.startswith("echo 78 25"):
                line = line.replace("{lat}", f"{lat:.2f}").replace("{lon}", f"{lon:.2f}")
            
            elif line.startswith("echo 78 23"):
                line = line.replace("{mag}", f"{magnitude:.1f}")
                
            elif line.startswith("echo 78 21"):
                line = line.replace("{loc}", loc_name)

            # elif line.startswith("echo 90 1.5 "):
            #     now = datetime.now()
            #     now = now.strftime("%Y-%m-%d %H:%M:%S")
            #     line = line.replace("{now}", now)
                
            elif line.startswith("gmt basemap -R{lon}/{lon}/{lat}/{lat}"):
                # 设置地图范围（以震中为中心）
                line = (f"gmt basemap -R{lon-0.5:.2f}/{lon+0.5:.2f}/"
                       f"{lat-0.4:.2f}/{lat+0.4:.2f} -JM{lon:.2f}/{lat:.2f}/3.5i -Ba0.2f0.1 -Y0.7i -X0.5i\n")
            elif line.startswith("gmt meca"):
                line = line.replace("{fmeca}", fmeca)
                
            elif line.startswith("echo {lon} {lat} "):
                line = line.replace("{lon} {lat}", f"{lon:.2f} {lat:.2f}")
            modified_lines.append(line)
        
        # 写入修改后的脚本
        sh_dir = os.path.join(fig_dir, "plot_meca.sh")
        with open(sh_dir, "w", encoding='utf-8') as f:
            f.writelines(modified_lines)
        # print(f"GMT脚本已生成: {sh_dir}")
        
    except IOError as e:
        print(f"错误：读写GMT脚本文件失败: {e}")
        return False
    
    print("正在进行GMT绘图...")
    # 执行GMT绘图脚本
    try:
        # 检查脚本是否可执行
        if not os.access(sh_dir, os.X_OK):
            os.chmod(sh_dir, 0o755)  # 添加执行权限
            
        # 执行GMT脚本
        result = subprocess.run(
            ['bash', sh_dir], 
            capture_output=True, 
            text=True,
            check=False,  # 不自动抛出异常，便于后续处理
            timeout=300   # 设置5分钟超时
        )
        
        # 检查执行结果
        if result.returncode != 0:
            print(f"GMT脚本执行失败，返回码: {result.returncode}")
            print(f"标准错误输出: {result.stderr}")
            return False
        else:
            print("GMT绘图完成")

            
    except subprocess.TimeoutExpired:
        print("错误：GMT绘图超时（超过5分钟）")
        return False
    except Exception as e:
        print(f"错误：执行GMT脚本时发生未知错误: {e}")
        return False
    
    send_wx = False
    if send_wx:
        # 发送微信通知
        try:
            print("正在进行微信推送...")
            
            # 创建微信机器人实例并发送图片
            wechat = WeChat()
            # wechat.TOUSER="daizonghui"
            
            now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            message = f"{loc_name}M{magnitude:.1f}地震震源机制解报告如下：\n报告由MecaFlow产出和推送\n推送时间:{now}"
            wechat.send_text(message)
            
            # 检查图片文件是否生成
            fig = os.path.join(fig_dir, 'Meca.png')
            if os.path.exists(fig):
                # print(f"图片文件已生成: {fig}")
                success = wechat.send_image(fig)
                if success:
                    # print("微信推送成功")
                    pass
                else:
                    print("警告：微信推送失败")
                    return True  # 绘图成功，只是微信发送失败
                
            else:
                print(f"警告：图片文件不存在: {fig}")
                return False  # 绘图失败
                
        except Exception as e:
            print(f"警告：发送微信通知时发生错误: {e}")
            # 微信发送失败不影响绘图主流程，返回True表示绘图成功
            return True

    return True

# 主程序入口（当脚本直接运行时执行）
if __name__ == "__main__":
    # 示例：测试函数
    test_catalog = {
        "epi_lon": 116.5,
        "epi_lat": 40.2,
        "cata_id": "test_earthquake",
        "foc_depth": 10.0
    }
    
    # 检查测试数据目录是否存在
    test_dir = os.path.join("./Data", test_catalog["cata_id"], "SKHASH/Output")
    if os.path.exists(test_dir):
        result = plot_meca(test_catalog)
        # print(f"绘图结果: {'成功' if result else '失败'}")
    else:
        print(f"警告：测试数据目录不存在: {test_dir}")