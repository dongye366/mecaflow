import numpy as np
from src.POI.Waveform import Waveform
import obspy, os
from src.POI import plotresult
import scipy.io as scio
import time 
from src.POI import config
from src.POI import data_pipeline

cfg = config.Config()
output_resfile = cfg.output_resfile

class calc_solu(object):
    
    def solutionset(self, i,name,data,sampleinterval,isinterpolate,judge_scale,outdir):
        # print(i,name,data,sampleinterval,isinterpolate,judge_scale,outdir)
        t1 = time.time()
        print('Start calculating for %s'%(name.split('.t')[0]))
        a = Waveform('%s' % (name))
        
        a.importdata(data, sampleinterval) 
        a.interpolate(isinterpolate)
        a.denseunique()
        a.denselong(judge_scale, 20)
        a.extremearr()
        a.densebin()
        b = a.constructstate()
        [c,c_num] = b.markovmatrix()
        d = b.ampprobcalculate()
        output_resfile(a,b,c,d,c_num,name,outdir,\
                    cfg.is_write_matfile,cfg.is_plot_picking_fig)
        t2 = time.time()
        print('Time cost: %.3fs'%(t2-t1))
        return 
