#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Mar 20 11:50:02 2024

@author: dzh
"""

import pandas as pd
from datetime import datetime
import math
import os


phase = '../input/example.pha'


result = ''
with open(phase,'r') as f:
    for line in f:
        if line.startswith('#'):
            info = line.strip('\n').split(',')
            event_time = datetime.strptime(info[1],'%Y-%m-%dT%H:%M:%S.%fZ' )
            event_lat = float(info[2])
            event_lon = float(info[3])
            event_dep = float(info[5])
            event_mag = float(info[4])
            
            event_id = info[0].strip('#')
            # print(event_id)
            del info
            
            lat_degrees = math.floor(event_lat)
            lat_minutes = event_lat - lat_degrees
            lon_degrees = math.floor(event_lon)
            lon_minutes = event_lon - lon_degrees
            
            event_line = '%4i%2i%2i%2i%2i%5.2f%2i %5.2f%3iE%5.2f%5.2f'%(
                        event_time.year,event_time.month,event_time.day,event_time.hour,
                        event_time.minute,event_time.second,lat_degrees,lat_minutes*60.,
                        lon_degrees,lon_minutes*60.,event_dep)
            del lat_degrees,lat_minutes,lon_degrees,lon_minutes
            
            
            
            num_p = 0
            polarity_line = ''
            # fdir = os.path.join('./RawResult','%s.%s.')
            for root,dirs,files in os.walk('./RawResult'):
                files.sort()
                for file in files:
                    if not file.startswith(f'{event_id}.{event_id}.'):
                        del file
                        continue
                    fdir = os.path.join('./RawResult',file)
                    df = pd.read_csv(fdir,sep=' |:',header=None,engine='python',
                                     names=['file','s','i','solution_id','a','arrivaltime','o',
                                            'u','overall_up','p','up','d','down','un','unknown'])
                    # print(df)
                    arrivaltimes = df['arrivaltime'].values
                    df['arrivaltime'] = abs(arrivaltimes-2.5)
                    min_row = df.loc[df['arrivaltime'].idxmin()]
                    del arrivaltimes
                    
                    if min_row.up >0.5:
                        polarity = 'U'
                    elif min_row.down > 0.5:
                        polarity = 'D'
                    else:
                        del file,fdir,df,min_row
                        continue
                    
                    if min_row.up >= 0.75 or min_row.down >= 0.75:
                        onset = 'I'
                    else:
                        onset = 'E'
                        
                    onset = 'I' 
                    
                    _,_,net,sta,_ = file.split('.')
                    polarity_line += '%-4s %2s  BHZ %s %s\n'%(sta,net,onset,polarity)
                    num_p += 1
                    
                    del file,fdir,df,min_row,polarity,onset,net,sta
                del root,dirs,files
            
            event_line += '%6i                                           %5.2f %5.2f                                        %4.2f      %16s\n'%(
                num_p, 0.1, 0.1,event_mag,event_id)
            
            print(event_line.replace('       ',' ').replace('     ',' ').replace('  ',' ').strip('\n'))
            if num_p>=5:
                result += event_line
                result += polarity_line
                result += '                                                                 %7s\n'%event_id
            del event_time,event_lat,event_lon,event_dep,event_mag,event_id,num_p,event_line,polarity_line
            
        del line
    f.close()
    del f
del phase


with open('polarity.phase','w') as f:
    f.write(result)
    f.close()
    del f
