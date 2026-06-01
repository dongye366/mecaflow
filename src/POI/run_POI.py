import os, sys, glob
import numpy as np
import argparse
import config
import data_pipeline
from Waveform import Waveform
from single import calc_solu
import obspy, time
from obspy import UTCDateTime
import plotresult
import multiprocessing as mp
import warnings

warnings.filterwarnings("ignore")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    
    parser.add_argument('--data_dir', type=str,
                        default='./input/')                
    parser.add_argument('--input_ctlg', type=str,
                        default='./input/example.pha')
    parser.add_argument('--time_range', type=str,
                        default='20000101-20300101')      
    parser.add_argument('--out_path', type=str,
                        default='./output/')                         
    args = parser.parse_args()


if not os.path.exists('./output/Figure'):
    os.makedirs('./output/Figure')
if not os.path.exists('./output/RawResult'):
    os.makedirs('./output/RawResult') 


#get time range
start_date, end_date = [UTCDateTime(date) for date in args.time_range.split('-')]
print('---------------------------------------------------------------')
print('Time range: {} to {}'.format(start_date.date, end_date.date))

#init output file
outputdir=args.out_path
if not os.path.exists(outputdir): 
    os.makedirs(outputdir)
    
#load input file
cfg = config.Config()
phases, evtpha_num = cfg.get_ctlg(args.input_ctlg)
load_waveform = cfg.load_waveform
get_data_path = cfg.get_data_path
output_resfile = cfg.output_resfile
current_data_dir = args.data_dir
max_processes = 10

t1 = time.time()
with mp.Pool(processes=max_processes) as pool:
    for phase in phases:
        num_in_ctlg =   phase[0]
        evt_id =        phase[1]
        phasenum =      evtpha_num[int(num_in_ctlg)]
        netsta =        phase[2]
        [net,sta] =     phase[2].split('.')
        if phase[3] == '-1': continue
        utctimedata =   UTCDateTime(phase[3])
        evt_coords =    phase[4]
        evt_mag =       phase[5]
        if phasenum < cfg.min_phasenum: continue
        if evt_mag  < cfg.min_magnitude: continue
        output_name = '%s.%s.%s.txt'%(evt_id,net,sta)
        out_path = os.path.join(outputdir,'RawResult',output_name)
        if os.path.exists(out_path): 
            print('Existed!')
            continue
        # if out of timerange, continue
        if utctimedata < start_date or utctimedata >= end_date:
            continue
        data_path = get_data_path(current_data_dir,evt_id,net,sta)
        if data_path == -1:
            continue
        
        stream = load_waveform(utctimedata,cfg.data_len,data_path,\
                cfg.freq_band[0],cfg.freq_band[1])
        #print(stream)
        if stream == 0:
            continue
        if len(stream) == 0:
            #print(len(stream))
            continue
        Zdata = stream[0].data

        args = (evt_id,output_name,Zdata,cfg.sampleinterval,cfg.isinterpolate,cfg.judge_scale,outputdir)
        #calc_solu().solutionset(evt_id,output_name,Zdata,cfg.sampleinterval,cfg.isinterpolate,cfg.judge_scale,outputdir)
        pool.apply_async(calc_solu().solutionset, args)
    pool.close()
    pool.join()

t2 = time.time()
print('Total time : %.3fs.'%(t2-t1))




