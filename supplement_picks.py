# -*- coding: utf-8 -*-
"""
Created on Fri Apr 10 07:26:02 2026

@author: dzh
"""

import os
import sys
import shutil
import pandas as pd
import numpy as np
from datetime import datetime
from obspy.geodetics.base import gps2dist_azimuth
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error

# Function to calculate distance between station and epicenter
def calculate_distance(station_name, station_coords, epi_lat, epi_lon):
    net, sta = station_name.split(".")
    sta_lon, sta_lat = station_coords.get(station_name, (None, None))
    if sta_lon is None or sta_lat is None:
        return 0.0  # Return 0 if the station is not found
    dis, _, _ = gps2dist_azimuth(epi_lat, epi_lon, sta_lat, sta_lon)
    return dis / 1000  # Convert to kilometers

# Vectorized function to get travel time
def get_travel_time(pick_vals, origin_time):
    valid_picks = pick_vals != '-1'
    travel_times = np.full(pick_vals.shape, -1.0)
    valid_mask = valid_picks & (~pd.isna(pick_vals))
    travel_times[valid_mask] = (pd.to_datetime(pick_vals[valid_mask], format='%Y-%m-%dT%H:%M:%S.%fZ') - origin_time).dt.total_seconds()
    return travel_times

def read_phase(catalog=None):
    # Extract catalog data
    cata_id = catalog["cata_id"]
    epi_lat = catalog["epi_lat"]
    epi_lon = catalog["epi_lon"]
    ori_time_str = catalog["ori_time"]
    origin_time = datetime.strptime(ori_time_str, '%Y-%m-%d %H:%M:%S.%f')

    # File paths
    fphase = os.path.join(f"./Data/{cata_id}/phase/phase.dat")
    fstation = os.path.join(f"./Data/{cata_id}/stations.dat")

    # Read raw phase data and stations information
    phase_raw = pd.read_csv(fphase, skiprows=1, names=["station", "ppick", "spick"])
    stations = pd.read_csv(fstation, sep="\s+", names=["lon", "lat", "net", "sta", "chan", "ele"])

    # Create a dictionary for station coordinates to avoid repeated searches
    station_coords = {f"{net}.{sta}": (lon, lat) for lon, lat, net, sta, _, _ in stations.itertuples(index=False)}

    # Calculate distances to epicenter (vectorized)
    phase_raw['distance'] = phase_raw['station'].apply(calculate_distance, args=(station_coords, epi_lat, epi_lon))

    # Calculate travel times (vectorized)
    p_travel = get_travel_time(phase_raw['ppick'], origin_time)
    s_travel = get_travel_time(phase_raw['spick'], origin_time)

    # Merge the travel times and distance with phase_raw to keep all original columns
    phase_raw['P_travel_time'] = p_travel
    phase_raw['S_travel_time'] = s_travel
    phase_raw['distance'] = phase_raw['distance']  # Keep the distance column as well

    return phase_raw


def read_picks(catalog=None):
    # Extract catalog data
    cata_id = catalog["cata_id"]
    ori_time_str = catalog["ori_time"]
    origin_time = datetime.strptime(ori_time_str, '%Y-%m-%d %H:%M:%S.%f')
    epi_lat = catalog["epi_lat"]
    epi_lon = catalog["epi_lon"]

    # File paths
    fpick_p = os.path.join(f"./Data/{cata_id}/phasenet/picks/temp.p")
    fpick_s = os.path.join(f"./Data/{cata_id}/phasenet/picks/temp.s")

    # Read pick data
    pick_p = pd.read_csv(fpick_p, names=["year", "month", "day", "net", "sta", "flag", "seconds", "pro", "amp"])
    pick_s = pd.read_csv(fpick_s, names=["year", "month", "day", "net", "sta", "flag", "seconds", "pro", "amp"])

    # Combine year, month, day into datetime and add seconds for travel time
    pick_p['pick_time'] = pd.to_datetime(pick_p[['year', 'month', 'day']].astype(str).agg('-'.join, axis=1)) + pd.to_timedelta(pick_p['seconds'], unit='s')
    pick_s['pick_time'] = pd.to_datetime(pick_s[['year', 'month', 'day']].astype(str).agg('-'.join, axis=1)) + pd.to_timedelta(pick_s['seconds'], unit='s')

    # Calculate travel time
    pick_p['travel_time'] = (pick_p['pick_time'] - origin_time).dt.total_seconds()
    pick_s['travel_time'] = (pick_s['pick_time'] - origin_time).dt.total_seconds()

    # Filter valid travel times
    pick_p = pick_p[pick_p['travel_time'] > 0]
    pick_s = pick_s[pick_s['travel_time'] > 0]

    # Read station information
    fstation = os.path.join(f"./Data/{cata_id}/stations.dat")
    stations = pd.read_csv(fstation, sep="\s+", names=["lon", "lat", "net", "sta", "chan", "ele"])

    # Calculate distance to epicenter (vectorized)
    stations['distance'] = stations.apply(lambda row: gps2dist_azimuth(epi_lat, epi_lon, row['lat'], row['lon'])[0] / 1000, axis=1)

    # Merge with pick data
    pick_p = pd.merge(pick_p, stations[['net', 'sta', 'distance']], on=['net', 'sta'], how='left')
    pick_s = pd.merge(pick_s, stations[['net', 'sta', 'distance']], on=['net', 'sta'], how='left')

    # Create the station column
    pick_p['station'] = pick_p['net'] + '.' + pick_p['sta']
    pick_s['station'] = pick_s['net'] + '.' + pick_s['sta']

    return pick_p, pick_s


def supplement_picks(catalog=None, plot=True):
    
    print("正在补充遗漏震相...")
    # 检查参数
    if not catalog:
        print("错误: catalog参数为空")
        sys.exit(1)
        
    # 检查震相文件是否存在
    fphase = os.path.join(f"./Data/{catalog['cata_id']}/phase/phase.dat")
    if not os.path.exists(fphase):
        print(f"错误: 关联震相文件不存在: {fphase}")
        sys.exit(1)
    
    # 读取关联震相
    phase = read_phase(catalog=catalog)
    # print(phase)
    # 分别筛选P S震相
    p_phase = phase[phase["P_travel_time"] != -1]
    s_phase = phase[phase["S_travel_time"] != -1]

    # 获取P波和S波的旅行时间与距离列
    p_dist = p_phase['distance'].values.reshape(-1, 1)
    p_time = p_phase['P_travel_time'].values
    s_dist = s_phase['distance'].values.reshape(-1, 1)
    s_time = s_phase['S_travel_time'].values

    # 创建线性回归模型
    model_p = LinearRegression()
    model_s = LinearRegression()
    
    # 线性拟合 P_travel_time 和 distance
    model_p.fit(p_dist, p_time )
    p_time_pred = model_p.predict(p_dist)
    rmse_p = np.sqrt(mean_squared_error(p_time, p_time_pred))

    # 线性拟合 S_travel_time 和 distance
    model_s.fit(s_dist, s_time)
    s_time_pred = model_s.predict(s_dist)
    rmse_s = np.sqrt(mean_squared_error(s_time, s_time_pred))

    # # 输出均方根误差
    # print(f'P波的均方根误差 (RMSE): {rmse_p}')
    # print(f'S波的均方根误差 (RMSE): {rmse_s}')
    
    # 读取PhasNet拾取震相
    pick_p, pick_s = read_picks(catalog=catalog)

    # 从pick_p 和 pick_s 中提取 travel_time 和 distance
    p_pick_dist = pick_p['distance'].values.reshape(-1, 1)
    p_pick_time = pick_p['travel_time'].values
    s_pick_dist = pick_s['distance'].values.reshape(-1, 1)
    s_pick_time = pick_s['travel_time'].values

    # 筛选符合拟合曲线的点(2倍RMSE)
    p_mask = np.abs(p_pick_time - model_p.predict(p_pick_dist)) < rmse_p*2.
    s_mask = np.abs(s_pick_time - model_s.predict(s_pick_dist)) < rmse_s*2.
    
    pindex = pick_p.index[p_mask]
    sindex = pick_s.index[s_mask]
    
    pnum = 0
    # 补充P波震相数据
    for i in pindex:
        station = f"{pick_p['net'][i]}.{pick_p['sta'][i]}"
        ppick = pick_p['pick_time'][i]
        
        # 更新震相数据
        if station not in phase['station'].values:
            # Create a new row to insert into phase
            new_row = pd.DataFrame({'station': [station],'ppick':[ppick.strftime('%Y-%m-%dT%H:%M:%S.%fZ')]})
            # Concatenate the new row with the existing phase DataFrame
            phase = pd.concat([phase, new_row], ignore_index=True)
            pnum += 1
        else:
            # Check if 'ppick' is -1 and update it with the new 'ppick' if it is
            station_idx = phase[phase['station'] == station].index[0]  # Get the index of the station
            if phase.loc[station_idx, 'ppick'] == '-1':  # Compare as string since 'ppick' is a string
                phase.loc[station_idx, 'ppick'] = ppick.strftime('%Y-%m-%dT%H:%M:%S.%fZ')
                pnum += 1
    snum = 0
    # 补充S波震相数据
    for i in sindex:
        station = f"{pick_s['net'][i]}.{pick_s['sta'][i]}"
        spick = pick_s['pick_time'][i]
        
        # 更新震相数据
        if station not in phase['station'].values:
            # Create a new row to insert into phase
            new_row = pd.DataFrame({'station': [station],'spick':[spick.strftime('%Y-%m-%dT%H:%M:%S.%fZ')]})
            # Concatenate the new row with the existing phase DataFrame
            phase = pd.concat([phase, new_row], ignore_index=True)
            snum += 1
        else:
            # Check if 'ppick' is -1 and update it with the new 'ppick' if it is
            station_idx = phase[phase['station'] == station].index[0]  # Get the index of the station
            if phase.loc[station_idx, 'spick'] == '-1':  # Compare as string since 'ppick' is a string
                phase.loc[station_idx, 'spick'] = spick.strftime('%Y-%m-%dT%H:%M:%S.%fZ')
                snum += 1
    
    num = pnum + snum
    # 如有补充震相，则替换原有震相文件
    if num>0:
        # 空值替换为-1
        phase.fillna(-1, inplace=True)

        fphase_ = os.path.join(f"./Data/{catalog['cata_id']}/phase/phase_raw.dat")
        
        # 移动文件并覆盖原有文件
        shutil.copy(fphase, fphase_)
        
        result = ""
        # 打开原文件并读取第一行
        with open(fphase, 'r') as source_file:
            first_line = source_file.readline()  # 读取第一行
        result += first_line
        
        
        for i in phase.index:
            result += f"{phase['station'][i]},{phase['ppick'][i]},{phase['spick'][i]}\n"

        # 将写入到新文件
        with open(fphase, 'w') as new_file:
            new_file.write(result.strip('\n'))
            
        
        print(f"共补充{num}个震相数据,其中：P波到时{pnum}个，S波到时{snum}个")
    else:
        print("没有遗漏震相")
        
    if plot:
        
        # P波与S波的筛选数据
        p_dist_selected = p_pick_dist[p_mask].flatten().tolist()
        p_time_selected = p_pick_time[p_mask].tolist()
        s_dist_selected = s_pick_dist[s_mask].flatten().tolist()
        s_time_selected = s_pick_time[s_mask].tolist()
        
        # 原有震相数据
        p_dist_real = p_dist.flatten().tolist()
        p_time_real = p_time.tolist()
        s_dist_real = s_dist.flatten().tolist()
        s_time_real = s_time.tolist()
        
        
        # 筛选出不在原有震相数据中的数据点（即补充的震相数据）
        pick_p_dis = []
        pick_p_tra = []
        for i,dis in enumerate(p_dist_selected):
            if not dis in p_dist_real:
                pick_p_dis.append(dis)
                pick_p_tra.append(p_time_selected[i])
        pick_s_dis = []
        pick_s_tra = []
        for i,dis in enumerate(s_dist_selected):
            if not dis in s_dist_real:
                pick_s_dis.append(dis)
                pick_s_tra.append(s_time_selected[i])
                
        # ===== 设置全局字体为 Times New Roman =====
        plt.rcParams['font.family'] = 'Times New Roman'
        plt.rcParams['xtick.labelsize'] = 14    # X轴刻度字体大小
        plt.rcParams['ytick.labelsize'] = 14    # Y轴刻度字体大小
        
        # 绘图
        fig, ax = plt.subplots(1, 1, figsize=(7, 8), dpi=300)
        # ---- P 波数据 ----
        ax.scatter(p_dist_real, p_time_real, color='#FF0000', label='Original P', 
                   alpha=1, s=50, edgecolor='black',linewidth=0.2)
        ax.scatter(pick_p_dis, pick_p_tra, color='#EAA221', label='Supplementary P', 
                   alpha=1, s=50, edgecolor='black',linewidth=0.2)
        x = [[min(p_dist_real)],[max(p_dist_real)]]
        y = model_p.predict(x)
        ax.plot(x, y, color='#F58D4D', label='Fitted P', linewidth=2, linestyle='--')
        
        # ---- S 波数据 ----
        ax.scatter(s_dist_real, s_time_real, color='#0F52BA', label='Original S', 
                   alpha=1, s=50, edgecolor='black',linewidth=0.2)
        ax.scatter(pick_s_dis, pick_s_tra, color='#87CEFA', label='Supplementary S', 
                   alpha=1, s=50, edgecolor='black',linewidth=0.2)
        x = [[min(s_dist_real)],[max(s_dist_real)]]
        y = model_s.predict(x)
        ax.plot(x, y, color='#6495ED', label='Fitted S', linewidth=2, linestyle='--')
        
        # ---- 坐标轴与样式统一 ----
        ax.set_title('P-wave and S-wave Travel Time vs Distance', fontsize=16, fontweight='bold')
        ax.set_xlabel('Distance (km)', fontsize=14)
        ax.set_ylabel('Travel Time (s)', fontsize=14)
        ax.legend(fontsize=12, loc='upper left')
        ax.grid(True, linestyle='--', alpha=0.5)
        ax.set_xlim(0, 130)
        ax.set_ylim(0, 40)
        ax.set_axisbelow(True)
        
        # 调整布局并显示
        plt.tight_layout()
        plt.savefig(f"./Data/{catalog['cata_id']}/Figure/SupplementPhase.png")
        

    
if __name__ == "__main__":
    catalog = {
        'cata_id': 'SD.20260409180350.067',
        'ori_time': '2026-04-09 17:58:44.500',
        'epi_lat': 37.57,
        'epi_lon': 119.06,
        'magnitude': 1.3,
        'foc_depth': 11,
        'loc_name': '山东东营市垦利区海域'
    }
    
    supplement_picks(catalog=catalog)
    