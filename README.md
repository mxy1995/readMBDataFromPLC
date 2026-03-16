# read Modbus Data From PLC（S7-1200）

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-GPL%20v3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Modbus](https://img.shields.io/badge/Protocol-Modbus%20TCP-green.svg)](https://www.modbus.org/)
[![SIEMENS](https://img.shields.io/badge/SIEMENS-S7_1200-blue)]()

根据今年CIMC逻辑算法的题目要求，需要对电梯的运行数据进行获取后再进行模型的训练。

由于很多同学不了解如何提取数据，故产生了这个源码。

工具采用Python 3.12开发，具体的依赖详见requirements.txt

熟悉的同学建议根据源码自行开发，不熟悉的同学，我也提供了一个简单的分发版，大家在release自取。

不是严谨的开发，所以可能有些性能没有考虑到，欢迎大家一起完善，目前支持实时数据采集与CSV记录。

@Lingyu Meng 20260314

## 特性

- **Modbus TCP 通信** - 与 SIEMENS S7-1200 PLC 稳定通信
- **多数据类型支持** - int16, uint16, int32, uint32, float32（虽然测试了浮点数，但是不建议使用！）
- **高精度采集** - 可配置采集间隔，批量读取优化
- **CSV 数据记录** - 自动生成带时间戳的数据文件

## 提供了一个方便的版本

- **独立 EXE 打包** - 无需 Python 环境即可运行
- **外部配置文件** - JSON 格式配置，无需重新打包

## 📁 项目结构

```
/
├── config.py              # 配置文件
├── config.json            # 外部配置文件（EXE版本使用）
├── data_converter.py      # 数据类型转换模块
├── modbus_client.py       # Modbus TCP 客户端
├── main.py                # 数据采集脚本（源码运行）
├── data_logger_exe.py     # 数据采集脚本（EXE打包）
├── requirements.txt       # 依赖库
└── README.md
```

## 快速开始 Get Start

### 环境要求

- Python 3.10+
- pymodbus >= 3.0.0

### 安装

```bash
# 克隆仓库
git clone https://github.com/mxy1995/readMBDataFromPLC.git
cd readMBDataFromPLC

# 安装依赖
pip install -r requirements.txt
```

### 运行

```bash
# 数据采集
python main.py
```

## 参数配置

### Python 配置文件（config.py）

如果你直接运行源码，那么修改如下的参数

```python
# PLC连接参数
PLC_IP = "192.168.0.200"
PLC_PORT = 502
UNIT_ID = 1

# 采集间隔（毫秒）
SAMPLE_INTERVAL_MS = 100

# 寄存器地址与数据类型映射

# 建议全部使用uint16
# 因为Modbus 协议本身以寄存器（16位字）为基本单位
REGISTER_TYPE_MAP = {
    0: ("uint16", "VALUE1"),
    1: ("uint16", "VALUE2"),
    2: ("uint16", "温度"),
    4: ("uint16", "计数器"),
}
```

### JSON 配置文件（config.json）

如果你直接使用我打包的exe版本，与可执行文件放在同一目录：

```json
{
    "plc_ip": "192.168.0.200",
    "plc_port": 502,
    "unit_id": 1,
    "sample_interval_ms": 100,
    "registers": {
        "0": {"type": "uint16", "name": "VALUE1"},
        "1": {"type": "uint16", "name": "VALUE2"},
        "2": {"type": "uint16", "name": "温度"}
    }
}
```

### 支持的数据类型

| 类型 | 占用寄存器 | 范围 |
|------|-----------|------|
| `int16` | 1 | -32,768 ~ 32,767 |
| `uint16` | 1 | 0 ~ 65,535 |
| `int32` | 2 | -2,147,483,648 ~ 2,147,483,647 |
| `uint32` | 2 | 0 ~ 4,294,967,295 |
| `float32` | 2 | IEEE 754 单精度浮点数 |


## 数据采集输出

运行数据采集后，生成的 CSV 文件格式：

```csv
时间戳,VALUE1(Addr0),VALUE2(Addr1),温度(Addr2)
2026-03-16 18:53:32.702,17095,-1311,25.6
2026-03-16 18:53:32.802,17096,-1310,25.7
...
```

控制台实时输出：

```
2026-03-16 18:53:32.702 | 17095 | -1311 | 25.6
2026-03-16 18:53:32.802 | 17096 | -1310 | 25.7
```

## 故障排除

### （1）连接失败

- 检查PLC通讯是否正确，端口是否正确，IP地址配置正确
- 确保PLC的Modbus TCP程序已经下载

### （2）数据读取异常

- 确认寄存器地址正确
- 验证PLC中已配置相应的保持寄存器

### （3）采集间隔不准确

- 这个其实比较正常！因为PLC扫描周期、网络周期等等等等的问题……
- 适当增大采集间隔（建议 >= 100ms），别给你电脑和PLC上压力

## wait for your IDEA！

欢迎提交 Issue 和 Pull Request！


## 作者

**Lenn Meng (Lingyu.Meng)**

---
## 许可

本项目采用 [GNU General Public License v3.0](https://www.gnu.org/licenses/gpl-3.0) 许可证分发。

```
MBTest - Modbus TCP Data Acquisition Tool
Copyright (C) 2026 Lenn Meng

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.
```
