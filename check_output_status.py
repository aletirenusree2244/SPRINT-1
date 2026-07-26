import os
import sqlite3
from openpyxl import load_workbook

root = os.getcwd()
print('cwd:', root)

screener_path = os.path.join(root, 'output', 'screener_output.xlsx')
peer_path = os.path.join(root, 'output', 'peer_comparison.xlsx')
print('screener_exists', os.path.exists(screener_path))
print('peer_exists', os.path.exists(peer_path))
if os.path.exists(screener_path):
    wb = load_workbook(screener_path, data_only=True)
    print('screener_sheets', len(wb.sheetnames), wb.sheetnames)
if os.path.exists(peer_path):
    wb2 = load_workbook(peer_path, data_only=True)
    print('peer_sheets', len(wb2.sheetnames), wb2.sheetnames)
radar_dir = os.path.join(root, 'reports', 'radar_charts')
print('radar_dir_exists', os.path.isdir(radar_dir))
if os.path.isdir(radar_dir):
    print('radar_file_count', len([f for f in os.listdir(radar_dir) if os.path.isfile(os.path.join(radar_dir, f))]))

config_path = os.path.join(root, 'screener_config.yaml')
print('config_exists', os.path.exists(config_path))

conn = sqlite3.connect(os.path.join(root, 'nifty100.db'))
cur = conn.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='peer_percentiles';")
print('peer_percentiles_table', cur.fetchone())
conn.close()
