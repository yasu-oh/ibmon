import logging
import re
import sys
import json
import time
import subprocess
import curses
from collections import defaultdict

METRIC_NAMES = ["PortXmitData", "PortRcvData"]
metrics = {}

def decode_str_list(line_list):
    return [x.decode("utf-8") for x in line_list]

def get_cmd_out(cmd):
    return decode_str_list(subprocess.Popen(cmd, stdout=subprocess.PIPE).stdout.readlines())

def ibstat_ports():
    lid7port = []
    ibstat = get_cmd_out("ibstat")
    for index, line in enumerate(ibstat):
        line = line.strip()
        match = re.match(r"Port [0-9]:", line)
        if match:
            number = line.split(' ')[1].replace(':', '')
            state = ibstat[index+1].split(':')[1].strip()
            an = re.match(r"Active", state)
            if an:
                lid = ibstat[index+4].split(':')[1].strip()
                lid7port.append((lid, number))
    return lid7port

def parse_counter_line(line, keys):
    if re.match(r"^[a-zA-z0-9]*\:\.\.\.*[0-9]*$", line):
        line = line.split(':')
        key = line[0]
        if key in keys:
            value = line[1].replace('.', '').strip()
            return (key, int(value))
    return ("", 0)

def parse_counters(counters, keys):
    counts = {}
    for line in counters:
        key, value = parse_counter_line(line, keys)
        if key:
            logging.debug("[parse_counters] Found counter: %s=%s", key, value)
            counts[key] = value
    return counts

def traffic_counter(lid, port=1):
    command = ["/usr/sbin/perfquery", "-x", "-r", lid, port]
    logging.debug("[traffic_counters] Execute command: %s", " ".join(command))
    counters = get_cmd_out(command)
    return parse_counters(counters, METRIC_NAMES)

def init_metric():
    metrics["last_update"] = time.time()

def update_metric():
    global metrics

    time_since_last_update = time.time() - metrics["last_update"]
    logging.debug("[update_metrics] Update metrics after %ss", time_since_last_update)

    for lid, port in ibstat_ports():
        metric2counts = traffic_counter(lid, port)
        for metric in METRIC_NAMES:
            if metric not in metric2counts:
                metric2counts[metric] = 0
        metrics[lid] = {port: metric2counts}
        for metric in METRIC_NAMES:
            num_bytes = metric2counts[metric] * 4
            metrics[lid][port][metric.replace("Data", "Bytes")] = num_bytes
            metrics[lid][port][metric.replace("Data", "GB/s")] = num_bytes / (time_since_last_update * 1024*1024*1024)

    metrics["last_update"] = time.time()

def format_bytes(bytes_value):
    """バイト数を人間が読める形式に変換"""
    if bytes_value < 1024:
        return f"{bytes_value} B"
    elif bytes_value < 1024**2:
        return f"{bytes_value/1024:.1f} KB"
    elif bytes_value < 1024**3:
        return f"{bytes_value/1024**2:.1f} MB"
    elif bytes_value < 1024**4:
        return f"{bytes_value/1024**3:.1f} GB"
    else:
        return f"{bytes_value/1024**4:.1f} TB"

def draw_main_screen(stdscr, metrics, update_interval):
    """TUI画面を描画"""
    # 画面クリア
    stdscr.clear()
    
    # 画面サイズ取得
    height, width = stdscr.getmaxyx()
    
    # ヘッダー
    stdscr.addstr(0, 0, "InfiniBand Traffic Monitor", curses.A_BOLD | curses.A_REVERSE)
    stdscr.addstr(1, 0, f"Update interval: {update_interval}s")
    stdscr.addstr(2, 0, "=" * width)
    
    # ヘッダー行
    header = "LID         Port  TX Bytes     RX Bytes     TX GB/s      RX GB/s"
    stdscr.addstr(4, 0, header, curses.A_BOLD)
    stdscr.addstr(5, 0, "-" * len(header))
    
    # データ行
    row = 6
    for lid, ports in metrics.items():
        if lid == "last_update":
            continue
            
        for port, counters in ports.items():
            tx_bytes = counters.get("PortXmitBytes", 0)
            rx_bytes = counters.get("PortRcvBytes", 0)
            tx_gbps = counters.get("PortXmitGB/s", 0)
            rx_gbps = counters.get("PortRcvGB/s", 0)
            
            line = f"{lid:<10}  {port:<5}  {format_bytes(tx_bytes):<12}  {format_bytes(rx_bytes):<12}  {tx_gbps:<10.3f}  {rx_gbps:<10.3f}"
            stdscr.addstr(row, 0, line)
            row += 1
            
            if row >= height - 3:
                break
        if row >= height - 3:
            break
    
    # フッター
    stdscr.addstr(height-2, 0, "Press 'q' to quit", curses.A_REVERSE)
    stdscr.addstr(height-1, 0, "Note: This is a **Rough** traffic monitor for Infiniband, the bw below may be bigger than real bw")
    
    # 画面更新
    stdscr.refresh()

def main(stdscr):
    # 初期設定
    curses.curs_set(0)  # カーソルを非表示
    stdscr.nodelay(0)   # ブロッキング入力
    stdscr.timeout(100) # 100ms待機
    
    # 色の設定
    if curses.has_colors():
        curses.start_color()
        curses.init_pair(1, curses.COLOR_WHITE, curses.COLOR_BLACK)
        curses.init_pair(2, curses.COLOR_CYAN, curses.COLOR_BLACK)
        curses.init_pair(3, curses.COLOR_YELLOW, curses.COLOR_BLACK)
    
    logging.root.setLevel(logging.INFO)
    update_interval = 1 if len(sys.argv) == 1 else int(sys.argv[1]) # default is 1s

    init_metric()
    
    try:
        while True:
            update_metric()
            draw_main_screen(stdscr, metrics, update_interval)
            
            # キー入力処理
            key = stdscr.getch()
            if key == ord('q'):
                break
            
            # 更新間隔を待機
            start_time = time.time()
            while time.time() - start_time < update_interval:
                # 100msごとにキー入力をチェック
                key = stdscr.getch()
                if key == ord('q'):
                    return  # 終了処理
                time.sleep(0.1)
            
    except KeyboardInterrupt:
        pass
    except Exception as e:
        stdscr.clear()
        stdscr.addstr(0, 0, f"Error: {str(e)}")
        stdscr.refresh()
        time.sleep(2)

if __name__ == '__main__':
    curses.wrapper(main)
