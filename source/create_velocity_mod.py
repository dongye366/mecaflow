#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Aug  8 10:05:47 2024

@author: dzh
"""

import os
import math
import pandas as pd
import numpy as np
from scipy.interpolate import griddata


def create_vel_mod(lon=116.34, lat=37.16, save_path='./'):
    '''
    Extract the velocity model of a specified point from the USTClitho2.0 velocity model

    Parameters
    ----------
    lon : float, optional
        Position longitude. The default is 116.34.
    lat : float, optional
        Position latitude. The default is 37.16.

    Returns
    -------
    None.

    '''
    
    
    # Define xi and yi for interpolation
    xi, yi = np.array([lon]), np.array([lat])
    
    # Read velocity model
    dir_mod = os.path.join('./source/velocity_models','USTClitho2.0.txt')
    vel = pd.read_csv(dir_mod,sep='\s+',names=['lon','lat','dep','vp','vs'])
    del dir_mod
    
    # The depth list in the velocity model
    deps = vel['dep'].unique()
    deps.sort()
    
    
    lon_i = math.trunc(lon)
    array_lon = np.array([lon_i, lon_i+0.5, lon_i+1])
    index_lon = np.argmin(np.abs(array_lon- lon))
    lon_p = array_lon[index_lon]
    del lon_i,array_lon,index_lon
    lat_i = math.trunc(lat)
    array_lat = np.array([lat_i, lat_i+0.5, lat_i+1])
    index_lat = np.argmin(np.abs(array_lat - lat))
    lat_p = array_lat[index_lat]
    del lat_i,array_lat,index_lat
    
    if vel[(vel['lon']==lon_p)&(vel['lat']==lat_p)].shape[0] ==0:
        
        target_depth = [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,
                        31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,57,58,59,60]
        
        interpolated_vp = [ 2.93,3.5,4.0667,4.6333,5.2,5.4,5.6,5.85,6.1,6.175,6.25,6.325,6.4,6.425,6.45,
                            6.475,6.5,6.55,6.6,6.65,6.7,6.75,6.8,6.85,6.9,6.95,7,7.05,7.1,7.15,7.2,7.25,
                            7.67,8.09,8.0941,8.0981,8.1022,8.1063,8.1104,8.1144,8.1185,8.1226,8.1267,8.1307,
                            8.1348,8.1389,8.143,8.147,8.1511,8.1552,8.1593,8.1633,8.1674,8.1715,8.1756,
                            8.1796,8.1837,8.1878,8.1919,8.1959,8.2]
    else:
        vels = []
        for dep in deps:
            if dep>60:
                del dep
                continue
        
            # Filter the speed values at the current depth
            data = vel[vel['dep']==dep]
        
            points = np.array(list(zip(data['lon'], data['lat'])))
            vel_ = griddata(points, data['vp'].values, (xi, yi), method='linear')
            vels.append(vel_[0])
            # print(vel_[0])
            del dep,data,points,vel_
        
        
        # Perform depth interpolation
        target_depth = np.arange(0, 61, 1)
        interpolated_vp = np.interp(target_depth, deps[:len(vels)], vels)
        del vels
    
    result = '# Depth (km), Vp (km/s)\n'
    for i,dep in enumerate(target_depth):
        result += '%.1f,%.4f\n'%(dep,interpolated_vp[i])
        del i,dep
    
    os.makedirs(save_path,exist_ok=True)
    
    fname = os.path.join(save_path,"vel.txt")
    with open(fname,'w') as f:
        f.write(result.strip('\n'))
        f.close()
        del f
        
    del deps,xi, yi,target_depth,interpolated_vp,vel,lat_p,lon_p,result
