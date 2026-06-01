""" configure file """
import src.POI.data_pipeline as dp

class Config(object):
    def __init__(self):
        # 1. picker params
        self.data_len = 5                           # data len for calc
        self.isinterpolate = 1
        self.judge_scale = 5 / 2
        self.freq_band = [1, 20]                    # filter band(Hz)
        self.sampleinterval = 0.01                  # data sample interval(s/point)
        
        # 2. parameter for control output
        self.is_write_matfile = 0                   # if writing middle processes of picking
        self.is_plot_picking_fig = 0                # if ploting all the picking figure 
        self.min_phasenum = 5
        self.nearest_distance = 120                 # range for select data
        self.min_magnitude = -0.5
    
        # 3. data interface
        self.get_ctlg = dp.get_ctlg
        self.load_waveform = dp.load_waveform
        self.get_sta_dict = dp.get_sta_dict
        self.get_data_path = dp.get_data_path
        self.output_resfile = dp.output_resfile


