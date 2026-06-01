from obspy import read
import numpy as np
import re, glob, os
from src.POI import plotresult
from src.POI.Waveform import Waveform
import scipy.io as scio

def get_ctlg(filepath):
    # print('---------------------------------------------------------------')
    # print('Load phase file')
    phase_list = []
    evtpha_num = []
    phase_line = [0,0,0,0,[],0]
    num_in_ctlg = 0
    ctlgfile = open(filepath,'r')
    record = ctlgfile.readline()
    phase_num = 0
    while record:
        records = re.split('[,\n]',record)
        while '' in records:
            records.remove('')
        if records[0][0] == '#': # for PAL
            evtpha_num.append(phase_num)
            evt_num = records[0][1:]
            phase_num = 0
            num_in_ctlg += 1
            event_lat, event_lon, event_dep, event_m = \
                float(records[2]), float(records[3]), float(records[4]), float(records[5])
        if records[0][0] != '#':
            phase_num +=1
            net_sta = records[0]
            sta = net_sta.split('.')[-1]
            evt_coords = [event_lon,event_lat]
            phase_line[0] = num_in_ctlg
            phase_line[1] = evt_num
            phase_line[2] = records[0]
            phase_line[3] = records[1]  #for simple case
            #phase_line[1] = records[2]  #for manual pick res
            phase_line[4], phase_line[5]= [event_lon, event_lat, event_dep], event_m
            phase_list.append(phase_line[:]) 
        record = ctlgfile.readline()
    evtpha_num.append(phase_num)
    ctlgfile.close()
    return phase_list,evtpha_num

def load_waveform(tp,data_length,data_path,freq_min = 0.5,freq_max = 40):
    start_time = tp - data_length/2
    end_time = tp + data_length/2
    try:
        st = read(data_path, starttime = start_time, endtime = end_time)
    except:
        print('Data is not full! \n')
        return 0
    try:
        st = st.detrend('constant').detrend('demean')\
            .filter('bandpass', freqmin=freq_min, freqmax=freq_max)
    except:
        print('Data is not full! \n')
        return 0
    return st

def get_sta_dict(sta_file):
    sta_dict = {}
    f = open(sta_file); lines = f.readlines(); f.close()
    for line in lines:
        net_sta, lat, lon, ele = line.split(',')
        sta_dict[net_sta] = [float(lat),float(lon),-(float(ele)/1000)]
    return sta_dict

def get_data_path(data_dir, evt_id, net, sta):
    # get data paths
    #data_dict = []
    
    st_path = sorted(glob.glob(os.path.join(data_dir,'*_%s_%s_*Z.SAC'%(net, sta))))

    if len(st_path) == 1:
        return st_path[0]
    else:
        # print(len(st_path))
        print('%s_%s_%s is not exist'%(evt_id, net, sta))
        return -1
    """ # drop bad sta
    todel = [net_sta for net_sta in data_dict if len(data_dict[net_sta])!=3]
    for net_sta in todel: data_dict.pop(net_sta) """

def output_resfile(a,b,c,d,c_num,name,outputpath,iswrite1 = 0,iswrite2 = 0):
    rawdata_outputpath = os.path.join(outputpath,'RawResult/')
    figure_outputpath  = os.path.join(outputpath,'Figure/')
    if not os.path.exists(rawdata_outputpath):
        os.makedirs(rawdata_outputpath)
    if not os.path.exists(figure_outputpath):
        os.makedirs(figure_outputpath)
        
    # print(rawdata_outputpath,figure_outputpath)
    # print('%s' % (rawdata_outputpath) + '%s'%(name))
    
    if iswrite1 == 1:
        scio.savemat('%s' % (rawdata_outputpath) + '%s.mat' % (a.name),{'transitionmatrix': np.array(b.matrix),'ampprob': np.array(b.ampprob_up).astype('float64'), 'Apeak': b.Apeak, 'samplelength': b.samplength,'eigvalue':b.eigvalue,'bigeig':b.bigeig,'threshold':a.threshold})
    for i in range(0,c_num):
        b.estimation(i)
        if iswrite1 == 1:
            scio.savemat('%s' % (rawdata_outputpath) + '%s_timeprob_%d.mat'%(a.name,i),{'timeprob': c[i]})
        if iswrite2 == 1:
            plotresult.plotprob(a, b, i, name, figure_outputpath)
            #plotresult_graduate.plotprob(a, b, i, a.name, figure_outputpath)
        f = open('%s' % (rawdata_outputpath) + '%s'%(name), "a+")
        # print('%s ' % (name) + 'solution id:%d '%(i) +'arrivaltime:%.3f ' % (b.arrivalestimate) + 'overall up:%.5f ' % (np.float(np.sum(c[i] * d))) +  'up:%.3f '%(b.polarityup)+  'down:%.3f '%(b.polaritydown)+ 'unknown:%.3f '%(b.polarityunknown)+'\n')
        f.writelines('%s ' % (name) + 'solution id:%d '%(i) +'arrivaltime:%.3f ' % (b.arrivalestimate) + 'overall up:%.5f ' % (np.float(np.sum(c[i] * d))) +  'up:%.3f '%(b.polarityup)+  'down:%.3f '%(b.polaritydown)+ 'unknown:%.3f '%(b.polarityunknown)+'\n')
        f.close()

