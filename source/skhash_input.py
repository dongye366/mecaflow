#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Aug  7 12:56:46 2024

@author: dzh
"""

import os
import re
import sys
import json
import pandas as pd
from datetime import datetime
from obspy.geodetics import gps2dist_azimuth
from create_velocity_mod import create_vel_mod

def sorted_walk(top):
    for root, dirs, files in os.walk(top):
        # sort files 
        dirs.sort()
        files.sort()
        yield root, dirs, files
        
        
def mk_input_skhash(catalog=None):
    '''
    Create SKHASH input data file, including earthquake catalog, P-wave polarity, 
    S/P amplitude ratio, and station information
    

    Parameters
    ----------
    catalog : TYPE, 

    Returns
    -------
    None.

    '''
    
    cata_id = catalog['cata_id']
    
    savedir = os.path.join('./Data',cata_id,'SKHASH','Input')
    if not os.path.exists(savedir):
        os.makedirs(savedir)
        
    # Path to save catalog
    catadir = os.path.join(savedir,'catalog.txt')
    # Path to save P-polarities
    poldir = os.path.join(savedir,'pol.txt')
    # Path to save S/P ratios
    ampdir = os.path.join(savedir,'amp.txt')
    # Path to save station
    stadir = os.path.join(savedir,'station.txt')
    
    # velocity model
    dep,vp,vs = [],[],[]
    with open('./tt_db/mymodel.nd','r') as f:
        for line in f:
            if line.startswith('mantle'):
                del line
                break
            depth,v_p,v_s,_,_,_ = line.strip('\n').split()
            dep.append(float(depth))
            vp.append(float(v_p))
            vs.append(float(v_s))
    
            del line,depth,v_p,v_s
        f.close()
        del f
    model = pd.DataFrame({'depth':dep,'vp':vp,'vs':vs})
    del dep,vp,vs
    
    
    create_vel_mod(lon=catalog['epi_lon'], lat=catalog['epi_lat'], save_path=savedir)
    
    
    cata_str='time,latitude,longitude,depth,horz_uncert_km,vert_uncert_km,mag,event_id\n'
    amp_str='event_id,station,network,location,channel,sp_ratio,origin_latitude,origin_longitude,origin_depth_km'
    pol_str='event_id,station,network,location,channel,p_polarity,origin_latitude,origin_longitude,origin_depth_km,sr_dist_km'
    sta_str='network,station,location,channel,latitude,longitude,elevation'
    
    # catalog
    catastr = f"{catalog['ori_time']}, {catalog['epi_lat']}, {catalog['epi_lon']}, {catalog['foc_depth']}, 0, 0, {catalog['magnitude']}, {cata_id}"
    cata_str += catastr

    # Stations
    fstation = os.path.join("./Data",cata_id, "stations.dat")
    stations = pd.read_csv(fstation,sep='\s+',names=['lon','lat','net','sta','chan','ele'])
    for i in stations.index:
        sta_str += '\n%s,%s,--,%s,%.4f,%.4f,%.2f'%(
                    stations['net'][i],stations['sta'][i],
                    stations['chan'][i],stations['lat'][i],
                    stations['lon'][i],stations['ele'][i]
                    )
    
    # 从JSON文件读取震相
    fpicks = os.path.join("./Data",cata_id,'phasenet/result/picks.json')
    with open(fpicks, 'r') as f:
        data = json.load(f)
    picks = pd.DataFrame(data)  
    
    # 
    fphase = os.path.join("./Data",cata_id,'phase/phase.dat')
    phase = pd.read_csv(fphase,sep=",",names=['net_sta','pt','st'],skiprows=1)
    # print(phase)
    # 找到需要删除的行索引
    to_drop = phase[(phase['pt'] == '-1') | (phase['st'] == '-1')].index
    # 删除这些行
    phase = phase.drop(to_drop)
    
    for i in phase.index:
        net,sta = phase['net_sta'][i].split('.')
        pt = datetime.strptime(phase['pt'][i], "%Y-%m-%dT%H:%M:%S.%fZ")
        st = datetime.strptime(phase['st'][i], "%Y-%m-%dT%H:%M:%S.%fZ")
        # print(pt,st)
        
        sta_info = stations[(stations['net']==net)&(stations['sta']==sta)]
        
        
        pick_sta = picks[picks['id'].str.contains(phase['net_sta'][i])]
        pick_p = pick_sta[pick_sta['type']=='p']
        pick_s = pick_sta[pick_sta['type']=='s']
        # print(pick_p)
        if pick_p.shape[0]==1:
            # pick_p['amp'].values[0]
            amp_p = pick_p['amp'].values[0]
        else:
            for j in pick_p.index:
                timestamp = datetime.strptime(pick_p['timestamp'][j], "%Y-%m-%dT%H:%M:%S.%f")
                dt = abs((pt-timestamp).total_seconds())
                if dt<0.01:
                    amp_p = pick_p['amp'][j]
        if pick_s.shape[0]==1:
            amp_s = pick_s['amp'].values[0]
        else:
            for j in pick_s.index:
                timestamp = datetime.strptime(pick_s['timestamp'][j], "%Y-%m-%dT%H:%M:%S.%f")
                dt = abs((st-timestamp).total_seconds())
                if dt<0.01:
                    amp_s = pick_s['amp'][j]
        
        amp_str += f"\n{cata_id},{sta},{net},--,{sta_info['chan'].values[0]},{amp_s/amp_p:.2f},{catalog['epi_lat']},{catalog['epi_lon']},{catalog['foc_depth']}"
                
    poi_dir = os.path.join('Data',cata_id,'POIResult/RawResult')
    for root,dirs,files in os.walk(poi_dir):
        files.sort()
        for file in files:
            lname = file.split('.')
            net = lname[-3]
            sta = lname[-2]
            sta_info = stations[(stations['net']==net)&(stations['sta']==sta)]
            dis,az,daz = gps2dist_azimuth(catalog['epi_lat'],catalog['epi_lon'],
                                          sta_info['lat'].values[0], sta_info['lon'].values[0])
            dis /= 1000.
            
            fpoi = os.path.join(root,file)
            ppol = {'arrivaltime':[],'up':[],'down':[],'unknown':[]}
            with open(fpoi,'r') as f:
                for line in f:
                    # Remove letters from the string
                    line = re.sub(r'[a-zA-Z]', '', line)
                    line = line.strip('\n')

                    _,_,arrivaltime,_,up,down,unknown = line.split(":")
                    ppol['arrivaltime'].append(abs(float(arrivaltime)-2.5))
                    ppol['up'].append(float(up))
                    ppol['down'].append(float(down))
                    ppol['unknown'].append(float(unknown))
        
            ppol = pd.DataFrame(ppol)
                            
            # Filter the polarity result closest to 2.5 seconds
            index = ppol['arrivaltime'].idxmin()
            ppol = ppol.loc[index]
                
            if ppol.up > ppol.down and ppol.up > ppol.unknown:
                if ppol.up>1:
                    ppol.up = 1
                pol = ppol.up
            elif ppol.down > ppol.up and ppol.down > ppol.unknown:
                if ppol.down>1:
                    ppol.down = 1
                pol = -ppol.down
            elif ppol.unknown > ppol.up and ppol.unknown > ppol.down:
                pol = 0.0
        
            pol_str += f"\n{cata_id},{sta},{net},--,{sta_info['chan'].values[0]},{pol},{catalog['epi_lat']},{catalog['epi_lon']},{catalog['foc_depth']},{dis:.2f}"
        
    with open(catadir,'w') as f:
        f.write(cata_str)
        f.close()
        del f
    with open(poldir,'w') as f:
        f.write(pol_str)
        f.close()
        del f
    with open(ampdir,'w') as f:
        f.write(amp_str)
        f.close()
        del f
    with open(stadir,'w') as f:
        f.write(sta_str)
        f.close()
        del f


def creat_control_skhash(cata_id=None):
    """
    创建SKHASH参数控制文件
    
    功能：从模板控制文件生成SKHASH程序的控制文件
    
    参数:
        cata_id: 地震事件编码
    
    返回:
        None，直接生成control.txt文件
    """

    # 检查参数
    if not cata_id:
        print("错误: cata_id参数为空")
        sys.exit(1)

    # 检查模板控制文件是否存在
    template_file = 'source/control_file.txt'
    if not os.path.exists(template_file):
        print(f"错误: 模板控制文件不存在: {template_file}")
        sys.exit(1)
        
    control_str = ""
    try:
        with open(template_file, 'r') as f:
            for line in f:
                if line.startswith("Data/SKHASH/"):
                    line = line.replace("Data/SKHASH/", f"Data/{cata_id}/SKHASH/")
                control_str += line
    except Exception as e:
        print(f"错误: 读取模板控制文件失败: {e}")
        sys.exit(1)

    # 确保SKHASH目录存在
    skhash_input_dir = os.path.join('./Data', cata_id, "SKHASH/Input")
    try:
        os.makedirs(skhash_input_dir, exist_ok=True)
    except Exception as e:
        print(f"错误: 创建SKHASH目录失败: {e}")
        sys.exit(1)
        
    # 保存控制文件
    fcontrol = os.path.join(skhash_input_dir, "control.txt")
    try:
        with open(fcontrol, 'w') as f:
            f.write(control_str)
        # print(f"SKHASH控制文件已保存到: {fcontrol}")
    except Exception as e:
        print(f"错误: 保存控制文件失败: {e}")
        sys.exit(1)