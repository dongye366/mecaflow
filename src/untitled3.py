#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Aug  6 14:08:15 2024

@author: dzh
"""

import subprocess

# 编译 Fortran 脚本
subprocess.run(["gfortran", "ray_tracing.f", "-o", "ray_tracing"])

# 运行编译后的 Fortran 可执行文件，并捕获输出
# result = subprocess.run(["ray_tracing"], capture_output=True, text=True)

# 打印 Fortran 脚本的输出
# print(result.stdout)