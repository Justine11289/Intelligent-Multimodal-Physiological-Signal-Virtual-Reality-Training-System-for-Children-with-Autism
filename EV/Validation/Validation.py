import pandas as pd
import numpy as np
from scipy.stats import ttest_rel
import os

# 1. 設定路徑
BASE_PATH = r"C:\Users\User\Project\ASD\EV\Validation"
INPUT_FILE = os.path.join(BASE_PATH, "All.xlsx")
OUTPUT_FILE = os.path.join(BASE_PATH, "Paired_TTest_Results.xlsx")

def run_paired_ttest():
    if not os.path.exists(INPUT_FILE):
        print(f"錯誤：找不到檔案 {INPUT_FILE}")
        return

    excel_data = pd.read_excel(INPUT_FILE, sheet_name=None)
    all_results = {}
    
    for sheet_name, df in excel_data.items():
        if "統計" in sheet_name: continue
        print(f"正在分析分頁: {sheet_name}...")
        
        df.columns = [str(c).strip() for c in df.columns]
        
        # 自動識別分組欄位
        group_col = None
        for col in ['Stage', 'Label', 'Lebel']:
            if col in df.columns:
                group_col = col
                df = df.rename(columns={col: 'Group'})
                break
        
        # 識別身分欄位
        id_col = 'Name' if 'Name' in df.columns else ('ID' if 'ID' in df.columns else None)
        
        if not id_col or not group_col:
            continue
            
        features = [c for c in df.columns if c not in [id_col, 'Group', 'ID', 'Name', 'Unnamed: 0'] 
                    and pd.api.types.is_numeric_dtype(df[c])]
        
        sheet_res = []
        
        for feat in features:
            try:
                paired_data = df.pivot_table(index=id_col, columns='Group', values=feat)
                
                if 'Pre' in paired_data.columns and 'Post' in paired_data.columns:
                    valid_pairs = paired_data[['Pre', 'Post']].dropna()
                    n = len(valid_pairs)
                    
                    if n >= 2:
                        t_stat, p_val = ttest_rel(valid_pairs['Post'], valid_pairs['Pre'])
                        
                        # 計算統計量
                        pre_m, pre_s = valid_pairs['Pre'].mean(), valid_pairs['Pre'].std()
                        post_m, post_s = valid_pairs['Post'].mean(), valid_pairs['Post'].std()
                        
                        # ✅ 計算差異與百分比
                        raw_diff = post_m - pre_m
                        pct_change = (raw_diff / pre_m * 100) if pre_m != 0 else 0
                        
                        sheet_res.append({
                            '指標名稱': feat,
                            '樣本數 (N)': n,
                            'Pre Mean (SD)': f"{pre_m:.3f} ({pre_s:.3f})",
                            'Post Mean (SD)': f"{post_m:.3f} ({post_s:.3f})",
                            '平均差異 (Raw)': round(raw_diff, 4),
                            '差異百分比 (%)': f"{pct_change:+.2f}%", # ✅ 這裡就是你要的趴樹
                            't 統計量': round(t_stat, 4),
                            'p-value': round(p_val, 4),
                            '顯著性': '*' if p_val < 0.05 else ('**' if p_val < 0.01 else '')
                        })
            except Exception as e:
                print(f"跳過 {feat}: {e}")
        
        if sheet_res:
            all_results[sheet_name] = pd.DataFrame(sheet_res)

    if all_results:
        with pd.ExcelWriter(OUTPUT_FILE) as writer:
            for name, res_df in all_results.items():
                res_df.to_excel(writer, sheet_name=name, index=False)
        print(f"\n[成功] 分析完成！已包含百分比。")

if __name__ == "__main__":
    run_paired_ttest()