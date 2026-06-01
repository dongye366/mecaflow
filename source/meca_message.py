#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Jan 21 13:43:32 2026

@author: daizh
"""

import re
import os
import numpy as np
import pandas as pd


def meca_message(catalog=None):
    
    # print("正在提取震源机制解反演结果")
    # 根路径
    root = os.path.join("./Data",catalog["cata_id"])
    
    # 震源机制解反演结果路径
    meca_dir = os.path.join(root,"SKHASH/Output")
    if not os.path.exists(meca_dir):
        print("警告：震源机制解反演结果存放路径不存在")
        return None
    
    # SKHASH反演结果
    fmeca1 = os.path.join(meca_dir,"out.txt")
    if not os.path.exists(meca_dir):
        print(f"警告：反演结果不存在 {fmeca1}")
        return None
    meca_1 = pd.read_csv(fmeca1,sep=",",header=0)
    # print(meca_1)
    
    # dsretc计算结果
    fmeca2 = os.path.join(meca_dir,"meca.txt")
    if not os.path.exists(meca_dir):
        print(f"警告：反演结果不存在 {fmeca2}")
        return None
    
    
    meca_2 = {}
    for n in meca_1.index:
        meca_2[n] = {"quality": meca_1["quality"][n]}

    n = 0
    with open(fmeca2,'r') as f:
        for i,line in enumerate(f):
            # 提取节面参数
            if "Dip,Strike,Rake" in line:
                # 删除所有英文字母（大小写）和逗号
                line = re.sub(r'[a-zA-Z,]', '', line)
                dip,strike,rake = line.split()
                # print(i,dip,strike,rake)
                
                if 'a' not in meca_2[n]:
                    meca_2[n]['a'] = {"dip":dip, "strike":strike, "rake":rake}
                else:
                    meca_2[n]['b'] = {"dip":dip, "strike":strike, "rake":rake}
                    
            # 提取P、T轴参数
            elif "Lower Hem. Trend, Plunge of P,T" in line:
                # 删除所有英文字母（大小写）和逗号
                line = re.sub(r'[a-zA-Z,]', '', line)
                _,p_trend,p_plunge,t_trend,t_plunge = line.split()
                # print(i,p_trend,p_plunge,t_trend,t_plunge)
                meca_2[n]['p_trend']=p_trend
                meca_2[n]['t_trend']=t_trend
                meca_2[n]['p_plunge']=p_plunge
                meca_2[n]['t_plunge']=t_plunge
                
                n += 1
                
                
    return meca_2
                
    
    
if __name__ == "__main__":
    catalog ={'cata_id':'SD.20260119113559.270',
              'ori_time':'2026-01-19 11:32:53.100',
              'epi_lat':36.53,
              'epi_lon':118.43,
              'magnitude':2.4,
              'foc_depth':10,
              'loc_name':'山东潍坊市青州市'}
    meca = meca_message(catalog=catalog)