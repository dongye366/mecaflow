import os
import argparse
from src.POI import config
from src.POI.single import calc_solu
import time
from obspy import UTCDateTime
import multiprocessing as mp
import warnings

warnings.filterwarnings("ignore")

def run_poi(cata_id=None):
    
    print("*" * 25 + " [4/6] P波初动极性拾取 " + "*" * 26)
    print("开始识别P波初动极性（耗时较长，请耐心等待）...")
    
    parser = argparse.ArgumentParser()
    
    parser.add_argument('--data_dir', type=str,
                        default=f'./Data/{cata_id}/SAC')                
    parser.add_argument('--input_ctlg', type=str,
                        default=f'./Data/{cata_id}/phase/phase.dat')
    parser.add_argument('--time_range', type=str,
                        default='20000101-21000101')      
    parser.add_argument('--out_path', type=str,
                        default=f'./Data/{cata_id}/POIResult')
    args = parser.parse_args()
    
    args.input_ctlg = os.path.join('./Data',cata_id,'phase/phase.dat')
    # print(args)
    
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
    max_processes = 5
    
    # t1 = time.time()
    with mp.Pool(processes=max_processes) as pool:
        for phase in phases:
            # print(phase)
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
            # print(out_path)
            if os.path.exists(out_path): 
                print('Existed!')
                continue

            data_path = get_data_path(current_data_dir,evt_id,net,sta)
            # print(data_path)
            if data_path == -1:
                continue
            stream = load_waveform(utctimedata,cfg.data_len,data_path,\
                    cfg.freq_band[0],cfg.freq_band[1])
            # print(stream)
            # stream[0].plot()
            if stream == 0:
                continue
            if len(stream) == 0:
                #print(len(stream))
                continue
            Zdata = stream[0].data
            args = (evt_id,output_name,Zdata,cfg.sampleinterval,cfg.isinterpolate,cfg.judge_scale,outputdir)
            # print(args)
            # calc_solu().solutionset(evt_id,output_name,Zdata,cfg.sampleinterval,cfg.isinterpolate,cfg.judge_scale,outputdir)
            pool.apply_async(calc_solu().solutionset, args)
        pool.close()
        pool.join()
    
    # t2 = time.time()
    # print('Total time : %.3fs.'%(t2-t1))
    # print("="*75)

# if __name__ == '__main__':    
#     run_poi()
    