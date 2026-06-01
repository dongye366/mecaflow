#!/usr/bin/env bash
gmt begin {save} png,pdf C-I${HOME}/.gmt/,I+m5p,E500

gmt gmtset PS_CHAR_ENCODING Standard+
gmt gmtset MAP_FRAME_TYPE=plain
gmt gmtset FORMAT_GEO_MAP=ddd.xF
gmt gmtset MAP_TICK_LENGTH_PRIMARY=-3p
gmt gmtset MAP_TICK_PEN_PRIMARY=0.5p
gmt gmtset MAP_FRAME_PEN=0.5p
gmt gmtset FONT=9p,4

# 固定的内容
#gmt basemap -R0/103/-1/49 -JX10i/5i -B0
echo 52.5 45  {title} | gmt text -R0/103/-1/49 -JX10i/5i -F+f18p,41,black
echo 22.5 3.5 图@%4%1.@%% 震源机制解反演结果 | gmt text -F+f10p,41
echo 22.5 1.5 '(震源机制解上方字母表示反演质量:@%4% A\076B\076C\076D @%%)' | gmt text -F+f9p,39
echo 60.0 1.5 图@%4%2.@%% 地震事件波形图 | gmt text -F+f10p,41
echo 72.5 39.5  表@%4%1.@%% 震源机制解参数 | gmt text -F+f10p,41

# 表格线条
echo 45 38 > ./temp/line.txt
echo 100 38 >> ./temp/line.txt
gmt plot ./temp/line.txt -W1p

# 表格列名
gmt text ./GMTData/col_name.txt -F+f9p,39

# 表格线条
echo 45 36 > ./temp/line.txt
echo 95 36 >> ./temp/line.txt
gmt plot ./temp/line.txt -W0.3p
# 表格线条
echo 45 34 > ./temp/line.txt
echo 100 34 >> ./temp/line.txt
gmt plot ./temp/line.txt -W0.3p

# 震源机制解参数
gmt text ./temp/parameter.txt -F+f9p,4

# 动态调整y坐标
echo 45 {y} > ./temp/line.txt
echo 100 {y} >> ./temp/line.txt
gmt plot ./temp/line.txt -W1p

# 波形图
gmt image {fig_wave} -Dg60/15+jCM+o0.5p/0.5p+w8c

echo 78 27 发震时间：@%4%{ori_time}@%% | gmt text -F+f10p,41+jML
echo 78 25 "@%41%震中位置：@%%{lat}@%12%\\260@%%N   {lon}@%12%\\260@%%E" | gmt text -F+f10p,4+jML
echo 78 23 "震    级：@%6%M@%%@%4%{mag}@%%"| gmt text -F+f10p,41+jML
echo 78 21 震中地名：{loc} | gmt text -F+f10p,41+jML


echo 78.0 18.0 相关说明：| gmt text -F+f8p,41,red+jML
echo 78.0 16.5 @%4%1.@%% 结果基于@%4%P@%%波初动和@%4%S/P@%%振幅比数据,采用 | gmt text -F+f8p,39,black+jML
echo 79.4 15.0 @%4%HASH@%%方法反演获得. | gmt text -F+f8p,39,black+jML
echo 78.0 13.5 @%4%2.@%% @%4%HASH@%%方法反演结果可能存在多组解. | gmt text -F+f8p,39,black+jML
echo 78.0 12.0 @%4%3.@%% 为了展示效果，对图@%4%2@%%中地震波形进行了 | gmt text -F+f8p,39,black+jML
echo 79.4 10.5 @%4%0.5~20Hz@%%带通滤波，滤波无实际意义. | gmt text -F+f8p,39,black+jML
echo 78.0 09.0 @%4%4.@%% 自动产出结果，未经人工复核. | gmt text -F+f8p,39,black+jML
#echo 77.5 09.0 | gmt plot -Sa6p -Gred


echo 90 3.0 本结果由@%4%MecaFlow@%%自动产出 | gmt text -F+f8p,39+jMC
echo 90 1.5 产出时间：@%4%$(date "+%Y-%m-%d %H:%M:%S")@%% | gmt text -F+f8p,39+jMC
gmt image ./GMTData/logo.png -Dg90/5+jCM+o0.5p/0.5p+w2c

# 震源机制解
gmt basemap -R{lon}/{lon}/{lat}/{lat} -JM{lon}/{lat}/3.5i -B0 -Y0.7i -X0.5i
gmt makecpt -T-1000/2000/1 -Cetopo1
gmt grdimage @earth_relief_03s -I -C

#gmt plot ./GMTData/CN-border-La.gmt -W0.2p,black
gmt plot ./GMTData/Fault/Q3.dat -W0.3p,black
gmt plot ./GMTData/Fault/Q4pl.dat -W0.3p,black
gmt plot ./GMTData/Fault/Q12.dat -W0.3p,black
gmt plot ./GMTData/Fault/Q12tc.dat -W0.3p,black,-
gmt plot ./GMTData/Fault/Qq.dat -W0.3p,black
        
gmt meca {fmeca} -Sa1.5c -Gred -L0.1p,black -C0.5p,red -Frwhite
echo {lon} {lat} | gmt plot -Sa0.4c -W0.1p,black -Gred -Ba0.2f0.1

gmt end
