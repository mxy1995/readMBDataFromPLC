"""
数据采集脚本 - Modbus TCP数据记录器（pyInstaller打包）

参数从外部config.json配置文件读取
放在exe同目录下，可修改PLC地址、采集间隔、寄存器配置


"""

import csv
import json
import os
import signal
import sys
import time
from datetime import datetime
from pathlib import Path

from pymodbus.client import ModbusTcpClient
from pymodbus.exceptions import ModbusException

import struct


# ============================================================
# 数据类型定义
# ============================================================
class DataType:
    """数据类型枚举"""
    INT16 = "int16"
    UINT16 = "uint16"
    INT32 = "int32"
    UINT32 = "uint32"
    FLOAT32 = "float32"

    REGISTER_COUNT = {
        "int16": 1,
        "uint16": 1,
        "int32": 2,
        "uint32": 2,
        "float32": 2
    }


# ============================================================
# 数据转换函数
# ============================================================
def register_to_int16(value: int) -> int:
    if value >= 0x8000:
        return value - 0x10000
    return value


def int16_to_register(value: int) -> int:
    if value < 0:
        return value + 0x10000
    return value


def registers_to_int32(registers: list) -> int:
    packed = struct.pack('>HH', registers[0], registers[1])
    return struct.unpack('>i', packed)[0]


def registers_to_uint32(registers: list) -> int:
    packed = struct.pack('>HH', registers[0], registers[1])
    return struct.unpack('>I', packed)[0]


def registers_to_float(registers: list) -> float:
    packed = struct.pack('>HH', registers[0], registers[1])
    return struct.unpack('>f', packed)[0]


# ============================================================
# Modbus客户端
# ============================================================
class ModbusClient:
    """Modbus TCP客户端"""

    def __init__(self, ip: str, port: int, unit_id: int, timeout: int = 3):
        self.ip = ip
        self.port = port
        self.unit_id = unit_id
        self.timeout = timeout
        self.client = None

    def connect(self) -> bool:
        try:
            self.client = ModbusTcpClient(
                host=self.ip,
                port=self.port,
                timeout=self.timeout
            )
            return self.client.connect()
        except Exception as e:
            print(f"连接失败: {e}")
            return False

    def disconnect(self):
        if self.client:
            self.client.close()
            self.client = None

    def read_holding_registers(self, address: int, count: int) -> list:
        if not self.client:
            return []
        try:
            result = self.client.read_holding_registers(
                address=address,
                count=count,
                device_id=self.unit_id
            )
            if result.isError():
                return []
            return list(result.registers)
        except ModbusException:
            return []


# ============================================================
# 配置加载
# ============================================================
def load_config() -> dict:
    """加载配置文件"""
    # 获取exe所在目录
    if getattr(sys, 'frozen', False):
        exe_dir = Path(sys.executable).parent
    else:
        exe_dir = Path(__file__).parent

    config_file = exe_dir / "config.json"

    if not config_file.exists():
        print(f"配置文件不存在: {config_file}")
        print("请创建config.json文件")
        return None

    with open(config_file, 'r', encoding='utf-8') as f:
        return json.load(f)


# ============================================================
# 数据记录器
# ============================================================
class DataLogger:
    """数据采集记录器"""

    def __init__(self, config: dict):
        self.config = config
        self.interval_ms = config.get('sample_interval_ms', 100)
        self.interval_s = self.interval_ms / 1000.0

        self.client = ModbusClient(
            ip=config['plc_ip'],
            port=config['plc_port'],
            unit_id=config.get('unit_id', 1)
        )

        self.registers = config.get('registers', {})
        self.csv_file = None
        self.csv_writer = None
        self.running = False

        # 生成CSV文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.csv_filename = f"data_log_{timestamp}.csv"

        # 准备表头
        self.headers = ["时间戳"]
        for addr in sorted(self.registers.keys(), key=int):
            info = self.registers[addr]
            self.headers.append(f"{info['name']}(Addr{addr})")

        # 计算寄存器范围
        self._calc_register_range()

    def _calc_register_range(self):
        """计算批量读取的寄存器范围"""
        addresses = [int(k) for k in self.registers.keys()]
        if not addresses:
            self.reg_start = 0
            self.reg_count = 1
            return

        self.reg_start = min(addresses)
        max_count = 0
        for addr_str, info in self.registers.items():
            addr = int(addr_str)
            dtype = info['type']
            count = DataType.REGISTER_COUNT.get(dtype, 1)
            max_count = max(max_count, addr - self.reg_start + count)
        self.reg_count = max_count

    def start(self):
        """启动数据采集"""
        print(f"连接 PLC: {self.config['plc_ip']}:{self.config['plc_port']}")
        if not self.client.connect():
            print("连接失败！请检查PLC配置。")
            return

        print("连接成功！")

        # 创建CSV文件
        self.csv_file = open(self.csv_filename, 'w', newline='', encoding='utf-8-sig')
        self.csv_writer = csv.writer(self.csv_file)
        self.csv_writer.writerow(self.headers)
        self.csv_file.flush()

        print(f"数据采集已启动")
        print(f"采集间隔: {self.interval_ms}ms")
        print(f"数据文件: {self.csv_filename}")
        print(f"按 Ctrl+C 停止采集\n")

        self.running = True
        self._run_loop()

    def stop(self):
        """停止数据采集"""
        self.running = False
        if self.csv_file:
            self.csv_file.close()
            print(f"\n数据已保存到: {self.csv_filename}")
        self.client.disconnect()
        print("连接已断开")

    def _run_loop(self):
        """采集循环"""
        next_time = time.perf_counter()

        while self.running:
            row = self._read_all_registers()
            if row:
                self.csv_writer.writerow(row)
                self.csv_file.flush()
                self._print_row(row)

            next_time += self.interval_s
            current_time = time.perf_counter()

            if current_time > next_time:
                next_time = current_time + self.interval_s

            sleep_time = next_time - time.perf_counter()
            if sleep_time > 0:
                time.sleep(sleep_time)

    def _print_row(self, row: list):
        """打印数据行"""
        parts = [str(row[0])]
        for value in row[1:]:
            parts.append(str(value))
        print(" | ".join(parts))

    def _read_all_registers(self) -> list:
        """批量读取并解析寄存器"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        row = [timestamp]

        all_registers = self.client.read_holding_registers(self.reg_start, self.reg_count)

        if not all_registers:
            return [timestamp] + [""] * len(self.registers)

        for addr_str in sorted(self.registers.keys(), key=int):
            info = self.registers[addr_str]
            data_type = info['type']
            reg_index = int(addr_str) - self.reg_start

            try:
                if data_type == DataType.INT16:
                    value = register_to_int16(all_registers[reg_index])
                elif data_type == DataType.UINT16:
                    value = all_registers[reg_index]
                elif data_type == DataType.INT32:
                    value = registers_to_int32(all_registers[reg_index:reg_index + 2])
                elif data_type == DataType.UINT32:
                    value = registers_to_uint32(all_registers[reg_index:reg_index + 2])
                elif data_type == DataType.FLOAT32:
                    value = registers_to_float(all_registers[reg_index:reg_index + 2])
                else:
                    value = all_registers[reg_index]
                row.append(value)
            except (IndexError, ValueError):
                row.append("")

        return row


logger = None


def signal_handler(sig, frame):
    global logger
    print("\n\n正在停止采集...")
    if logger:
        logger.stop()
    sys.exit(0)


def show_config(config: dict):
    """显示配置信息"""
    print("\n当前配置信息:")
    print("-" * 50)
    print(f"  PLC地址:    {config.get('plc_ip', 'N/A')}")
    print(f"  PLC端口:    {config.get('plc_port', 502)}")
    print(f"  从站ID:     {config.get('unit_id', 1)}")
    print(f"  采集间隔:   {config.get('sample_interval_ms', 100)} ms")
    print()
    print("  寄存器配置:")
    registers = config.get('registers', {})
    for addr in sorted(registers.keys(), key=int):
        info = registers[addr]
        print(f"    地址 {addr:>2s}: {info.get('type', 'N/A'):8s} - {info.get('name', 'N/A')}")
    print("-" * 50)


def main():
    global logger

    print("=" * 50)
    print("Modbus TCP 数据采集记录器")
    print("Create by Lingyu.Meng 20260316")
    print("=" * 50)

    # 加载配置
    config = load_config()
    if not config:
        input("\n按回车键退出...")
        return

    # 显示配置信息
    show_config(config)

    # 等待用户确认
    print("\n请确认配置无误，按回车键开始采集...")
    input()

    # 创建并启动记录器
    logger = DataLogger(config)
    signal.signal(signal.SIGINT, signal_handler)
    logger.start()


if __name__ == "__main__":
    main()
