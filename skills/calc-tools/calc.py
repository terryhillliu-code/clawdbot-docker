#!/usr/bin/env python3
"""硬件速算工具"""

import argparse
import math


def calc_power(cpu_tdp, cpu_count, gpu_tdp=0, gpu_count=0,
               dimm_count=0, dimm_watt=12, disk_count=0, disk_watt=10,
               fan_watt=80, psu_efficiency=0.94, misc_watt=50):
    """服务器功耗估算"""
    cpu_power = cpu_tdp * cpu_count
    gpu_power = gpu_tdp * gpu_count
    mem_power = dimm_count * dimm_watt
    disk_power = disk_count * disk_watt
    component_total = cpu_power + gpu_power + mem_power + disk_power + fan_watt + misc_watt

    # PSU 输入功率（考虑效率损耗）
    psu_input = component_total / psu_efficiency

    # 典型负载（70%利用率）
    typical_load = component_total * 0.7 / psu_efficiency

    print(f"⚡ 功耗估算")
    print(f"{'─' * 40}")
    print(f"  CPU:       {cpu_count} × {cpu_tdp}W = {cpu_power}W")
    if gpu_count > 0:
        print(f"  GPU:       {gpu_count} × {gpu_tdp}W = {gpu_power}W")
    if dimm_count > 0:
        print(f"  内存:      {dimm_count} × {dimm_watt}W = {mem_power}W")
    if disk_count > 0:
        print(f"  磁盘:      {disk_count} × {disk_watt}W = {disk_power}W")
    print(f"  风扇+其他: {fan_watt + misc_watt}W")
    print(f"{'─' * 40}")
    print(f"  组件总功耗: {component_total}W")
    print(f"  PSU效率:   {psu_efficiency * 100:.0f}%")
    print(f"  满载输入:   {psu_input:.0f}W ({psu_input / 1000:.2f}kW)")
    print(f"  典型负载:   {typical_load:.0f}W ({typical_load / 1000:.2f}kW)")
    print(f"  散热需求:   {psu_input * 3.412:.0f} BTU/h")
    print()

    # 建议PSU规格
    recommended_psu = math.ceil(psu_input / 100) * 100 * 1.2
    print(f"  💡 建议PSU: ≥{recommended_psu:.0f}W（留20%余量）")
    if gpu_count >= 4:
        print(f"  💡 GPU密集负载，建议3+1冗余PSU")


def calc_memory_bw(channels, frequency, width=8, cpu_count=1):
    """内存带宽计算"""
    # 理论带宽 = 通道数 × 频率 × 位宽 / 8 (Bytes)
    bw_per_cpu = channels * frequency * width / 1000  # GB/s
    total_bw = bw_per_cpu * cpu_count
    practical_bw = total_bw * 0.75  # 实际可达约75%

    print(f"💾 内存带宽")
    print(f"{'─' * 40}")
    print(f"  通道数:     {channels}")
    print(f"  频率:       {frequency} MT/s")
    print(f"  位宽:       {width} Bytes (64-bit)")
    print(f"  CPU数:      {cpu_count}")
    print(f"{'─' * 40}")
    print(f"  单CPU理论带宽: {bw_per_cpu:.1f} GB/s")
    print(f"  总理论带宽:    {total_bw:.1f} GB/s")
    print(f"  实际可达:      ~{practical_bw:.1f} GB/s (75%)")

    # DDR代际参考
    if frequency >= 6400:
        print(f"  💡 DDR5-{frequency}，当前高端配置")
    elif frequency >= 4800:
        print(f"  💡 DDR5-{frequency}，主流配置")
    elif frequency >= 3200:
        print(f"  💡 DDR4-{frequency}")


def calc_storage(disk_size, disk_count, raid_level=5, hot_spare=0, usable_ratio=0.85):
    """存储容量计算"""
    effective_disks = disk_count - hot_spare

    if raid_level == 0:
        raid_capacity = effective_disks * disk_size
        fault_tolerance = 0
    elif raid_level == 1:
        raid_capacity = (effective_disks // 2) * disk_size
        fault_tolerance = effective_disks // 2
    elif raid_level == 5:
        raid_capacity = (effective_disks - 1) * disk_size
        fault_tolerance = 1
    elif raid_level == 6:
        raid_capacity = (effective_disks - 2) * disk_size
        fault_tolerance = 2
    elif raid_level == 10:
        raid_capacity = (effective_disks // 2) * disk_size
        fault_tolerance = effective_disks // 2
    else:
        print(f"❌ 不支持 RAID{raid_level}，支持: 0, 1, 5, 6, 10")
        return

    usable = raid_capacity * usable_ratio
    raw = disk_count * disk_size
    overhead_pct = (1 - usable / raw) * 100

    print(f"💿 存储容量规划")
    print(f"{'─' * 40}")
    print(f"  磁盘规格:    {disk_size} TB × {disk_count} 块")
    print(f"  RAID级别:    RAID{raid_level}")
    print(f"  热备盘:      {hot_spare} 块")
    print(f"{'─' * 40}")
    print(f"  裸容量:      {raw:.2f} TB")
    print(f"  RAID容量:    {raid_capacity:.2f} TB")
    print(f"  可用容量:    {usable:.2f} TB ({usable_ratio * 100:.0f}%利用率)")
    print(f"  容错:        可坏 {fault_tolerance} 块盘")
    print(f"  空间开销:    {overhead_pct:.1f}%")


def calc_rack(server_u, server_watt, rack_u=42, rack_kw=20, pdu_redundancy=2):
    """机柜规划"""
    # U位限制
    usable_u = rack_u - 4  # 预留顶部通风+走线
    max_by_u = usable_u // server_u

    # 电力限制（考虑PDU冗余）
    power_per_pdu = rack_kw / pdu_redundancy * 1000
    max_by_power = int(power_per_pdu / server_watt)

    # 取较小值
    actual_max = min(max_by_u, max_by_power)
    total_power = actual_max * server_watt

    print(f"🏗️ 机柜规划")
    print(f"{'─' * 40}")
    print(f"  服务器:      {server_u}U, {server_watt}W")
    print(f"  机柜:        {rack_u}U, {rack_kw}kW, {pdu_redundancy}路PDU")
    print(f"{'─' * 40}")
    print(f"  可用U位:     {usable_u}U（预留4U通风）")
    print(f"  U位可放:     {max_by_u} 台")
    print(f"  电力可放:    {max_by_power} 台")
    print(f"  实际可放:    {actual_max} 台 ({'电力' if max_by_power < max_by_u else 'U位'}受限)")
    print(f"  机柜功耗:    {total_power}W ({total_power / 1000:.1f}kW)")
    print(f"  U位利用率:   {actual_max * server_u / usable_u * 100:.0f}%")
    print(f"  电力利用率:  {total_power / (rack_kw * 1000) * 100:.0f}%")

    if total_power / (rack_kw * 1000) > 0.8:
        print(f"  ⚠️ 电力利用率较高，注意散热")


def calc_network(port_speed, port_count, oversubscription=3):
    """网络带宽"""
    total_bw = port_speed * port_count
    uplink_bw = total_bw / oversubscription

    print(f"🌐 网络带宽")
    print(f"{'─' * 40}")
    print(f"  端口:         {port_count} × {port_speed}Gbps")
    print(f"  超配比:       {oversubscription}:1")
    print(f"{'─' * 40}")
    print(f"  接入总带宽:   {total_bw} Gbps ({total_bw / 1000:.1f}Tbps)")
    print(f"  需要上行:     {uplink_bw:.0f} Gbps")

    # 建议上行端口
    for speed in [400, 200, 100, 50, 25]:
        count = math.ceil(uplink_bw / speed)
        if count <= 8:
            print(f"  💡 建议上行:   {count} × {speed}Gbps")
            break


def list_calcs():
    """列出所有计算器"""
    print("🔢 可用计算器:\n")
    calcs = [
        ("power", "服务器功耗估算", "CPU/GPU/内存/磁盘/风扇 → 总功耗/散热"),
        ("memory-bw", "内存带宽计算", "通道数×频率×位宽 → 理论/实际带宽"),
        ("storage", "存储容量规划", "磁盘数×容量+RAID → 可用容量"),
        ("rack", "机柜空间规划", "服务器U位/功耗 → 可装台数"),
        ("network", "网络带宽", "端口速率×数量 → 上行需求"),
    ]
    for name, title, desc in calcs:
        print(f"  {name:12s}  {title}")
        print(f"  {'':12s}  {desc}")
        print()


def main():
    parser = argparse.ArgumentParser(description="硬件速算工具")
    sub = parser.add_subparsers(dest="action")

    sub.add_parser("list", help="列出计算器")

    p_power = sub.add_parser("power", help="功耗估算")
    p_power.add_argument("--cpu-tdp", type=float, required=True)
    p_power.add_argument("--cpu-count", type=int, default=2)
    p_power.add_argument("--gpu-tdp", type=float, default=0)
    p_power.add_argument("--gpu-count", type=int, default=0)
    p_power.add_argument("--dimm-count", type=int, default=0)
    p_power.add_argument("--dimm-watt", type=float, default=12)
    p_power.add_argument("--disk-count", type=int, default=0)
    p_power.add_argument("--disk-watt", type=float, default=10)
    p_power.add_argument("--fan-watt", type=float, default=80)
    p_power.add_argument("--psu-efficiency", type=float, default=0.94)

    p_mem = sub.add_parser("memory-bw", help="内存带宽")
    p_mem.add_argument("--channels", type=int, required=True)
    p_mem.add_argument("--frequency", type=int, required=True)
    p_mem.add_argument("--width", type=int, default=8)
    p_mem.add_argument("--cpu-count", type=int, default=1)

    p_stor = sub.add_parser("storage", help="存储容量")
    p_stor.add_argument("--disk-size", type=float, required=True, help="TB")
    p_stor.add_argument("--disk-count", type=int, required=True)
    p_stor.add_argument("--raid-level", type=int, default=5)
    p_stor.add_argument("--hot-spare", type=int, default=0)
    p_stor.add_argument("--usable-ratio", type=float, default=0.85)

    p_rack = sub.add_parser("rack", help="机柜规划")
    p_rack.add_argument("--server-u", type=int, required=True)
    p_rack.add_argument("--server-watt", type=float, required=True)
    p_rack.add_argument("--rack-u", type=int, default=42)
    p_rack.add_argument("--rack-kw", type=float, default=20)
    p_rack.add_argument("--pdu-redundancy", type=int, default=2)

    p_net = sub.add_parser("network", help="网络带宽")
    p_net.add_argument("--port-speed", type=float, required=True)
    p_net.add_argument("--port-count", type=int, required=True)
    p_net.add_argument("--oversubscription", type=float, default=3)

    args = parser.parse_args()

    if args.action == "power":
        calc_power(args.cpu_tdp, args.cpu_count, args.gpu_tdp, args.gpu_count,
                   args.dimm_count, args.dimm_watt, args.disk_count, args.disk_watt,
                   args.fan_watt, args.psu_efficiency)
    elif args.action == "memory-bw":
        calc_memory_bw(args.channels, args.frequency, args.width, args.cpu_count)
    elif args.action == "storage":
        calc_storage(args.disk_size, args.disk_count, args.raid_level,
                     args.hot_spare, args.usable_ratio)
    elif args.action == "rack":
        calc_rack(args.server_u, args.server_watt, args.rack_u,
                  args.rack_kw, args.pdu_redundancy)
    elif args.action == "network":
        calc_network(args.port_speed, args.port_count, args.oversubscription)
    elif args.action == "list":
        list_calcs()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
