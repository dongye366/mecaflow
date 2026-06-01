#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SEED to SAC Converter for mecaflow project
参考SeismicFlow的stage2模块实现
"""

import os
import sys
import glob
from obspy import read, UTCDateTime
from obspy.core import AttribDict

class SeedToSacConverter:
    def __init__(self, output_directory, network_code='HA'):
        self.output_directory = output_directory
        self.network_code = network_code
        self.stats = {'total_traces': 0, 'successful': 0, 'failed': 0}

    def generate_sac_filename(self, network, station, channel, starttime):
        """生成SAC文件名"""
        return f"{starttime.strftime('%Y_%m_%d_%H.%M.%S')}_{network}_{station}_{channel}.SAC"

    def convert_seed_to_sac(self, seed_file, event_info=None):
        """
        将单个SEED文件转换为SAC格式
        :param seed_file: SEED文件路径
        :param event_info: 事件信息字典（可选），包含震源位置等
        """
        try:
            # 读取SEED文件
            st = read(seed_file)
            print(f"读取SEED文件: {seed_file}")
            print(f"包含 {len(st)} 个波形道")
            
            # 提取日期字符串
            base_name = os.path.basename(seed_file)
            date_str = base_name.split('.')[0]
            
            # 构建输出目录
            sac_output_dir = os.path.join(self.output_directory, date_str)
            os.makedirs(sac_output_dir, exist_ok=True)
            
            # 存储台站信息
            station_info = ""
            
            # 遍历每个trace并保存为SAC文件
            for i, tr in enumerate(st):
                try:
                    # 获取道头信息
                    network = tr.stats.network or self.network_code
                    station = tr.stats.station
                    channel = tr.stats.channel
                    
                    # 生成SAC文件名
                    sac_filename = self.generate_sac_filename(network, station, channel, tr.stats.starttime)
                    sac_path = os.path.join(sac_output_dir, sac_filename)
                    
                    # 设置SAC头段
                    if not hasattr(tr.stats, 'sac'):
                        tr.stats.sac = AttribDict()
                    
                    # 如果提供了事件信息，设置事件相关头段
                    if event_info:
                        tr.stats.sac.evla = event_info.get('latitude', 0.0)
                        tr.stats.sac.evlo = event_info.get('longitude', 0.0)
                        tr.stats.sac.evdp = event_info.get('depth', 0.0)
                        tr.stats.sac.mag = event_info.get('magnitude', 0.0)
                    
                    # 设置台站信息头段
                    tr.stats.sac.stla = 0.0
                    tr.stats.sac.stlo = 0.0
                    tr.stats.sac.stel = 0.0
                    tr.stats.sac.kstnm = station
                    tr.stats.sac.knetwk = network
                    tr.stats.sac.kcmpnm = channel
                    
                    # 保存为SAC格式
                    tr.write(sac_path, format='SAC')
                    self.stats['successful'] += 1
                    
                    # 记录台站信息
                    station_info += f"{tr.stats.sac.stlo} {tr.stats.sac.stla} {network} {station} {channel[:-1]}Z {tr.stats.sac.stel}\n"
                    
                except Exception as e:
                    self.stats['failed'] += 1
                    print(f"  警告: 处理道 {i} 失败: {str(e)}")
            
            self.stats['total_traces'] = len(st)
            
            # 保存台站信息文件
            station_file = os.path.join(self.output_directory, date_str, 'stations.dat')
            with open(station_file, 'w') as f:
                f.write(station_info)
            
            print(f"✓ 转换完成: {self.stats['successful']}/{self.stats['total_traces']} 道成功")
            print(f"  输出目录: {sac_output_dir}")
            
            return True, sac_output_dir
            
        except Exception as e:
            print(f"✗ 处理SEED文件失败: {str(e)}")
            import traceback
            traceback.print_exc()
            return False, str(e)

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='SEED转SAC格式转换工具')
    parser.add_argument('--input', type=str, required=True, help='SEED文件路径')
    parser.add_argument('--output', type=str, default='./Data/SAC', help='SAC文件输出目录')
    parser.add_argument('--network', type=str, default='HA', help='默认网络代码')
    args = parser.parse_args()
    
    print('=' * 60)
    print('SEED转SAC格式转换工具')
    print('=' * 60)
    print(f'输入文件: {args.input}')
    print(f'输出目录: {args.output}')
    print(f'网络代码: {args.network}')
    print()
    
    # 检查输入文件
    if not os.path.exists(args.input):
        print(f'错误: 输入文件不存在: {args.input}')
        return 1
    
    # 创建转换器并执行转换
    converter = SeedToSacConverter(args.output, args.network)
    success, result = converter.convert_seed_to_sac(args.input)
    
    print()
    print('=' * 60)
    if success:
        print(f'转换成功! 输出目录: {result}')
        return 0
    else:
        print(f'转换失败: {result}')
        return 1

if __name__ == '__main__':
    sys.exit(main())