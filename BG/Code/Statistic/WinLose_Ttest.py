import pandas as pd
import numpy as np
from scipy import stats
from pathlib import Path

def win_lose_paired_ttest():
    file_input = input("請輸入您的特徵 Excel 檔案完整路徑: ").strip()
    file_path = Path(file_input.replace('"', '').replace("'", ""))
    
    if not file_path.exists():
        print(f"錯誤：找不到檔案於 {file_path}")
        return

    try:
        # 讀取 Excel 檔案
        excel_file = pd.ExcelFile(file_path)
        sheet_names = excel_file.sheet_names
        
        # 自動尋找包含 level 2 或 lv2 的分頁，若無則預讀第一個分頁
        sheet_name = next((s for s in sheet_names if 'level 2' in s.lower() or 'lv2' in s.lower()), sheet_names[0])
        df = pd.read_excel(excel_file, sheet_name=sheet_name)
        
        # 標準化欄位名稱：去除多餘空白，確保 EEG Amplitude 等特徵能正確對應
        df.columns = df.columns.str.replace(r'\s+', ' ', regex=True).str.strip()
        
        print(f"成功讀取分頁: {sheet_name}，總行數: {len(df)}")
        
        # 自動偵測事件欄位名稱與受試者 ID 欄位
        event_col = next((col for col in ['Event', 'event_name', 'Reward'] if col in df.columns), None)
        id_col = next((col for col in ['ID', 'No.', 'user_id'] if col in df.columns), 'ID')
        
        if not event_col:
            print(f"錯誤：找不到事件欄位 (Event/event_name/Reward)，現有欄位為: {df.columns.tolist()}")
            return
            
        print(f"使用 ID 欄位: '{id_col}', 事件欄位: '{event_col}'")
        
        # 確認是否存在 Win 與 Lose 事件
        unique_events = df[event_col].unique()
        print(f"偵測到的事件類型: {unique_events}")
        
        if 'Win' not in unique_events or 'Lose' not in unique_events:
            print("錯誤：在事件欄位中找不到 'Win' 或 'Lose'。")
            return

        # 分割 Win 與 Lose 資料集
        df_win = df[df[event_col] == 'Win']
        df_lose = df[df[event_col] == 'Lose']
        
        # 篩選出數值特徵欄位（包含 Amplitude、Band Power、Latency 等）
        non_feature_cols = [id_col, event_col, 'No.', 'Level', 'ID', 'user_id', 'Reward', 'Timestamp', 'SubEvent']
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        features = [f for f in numeric_cols if f not in non_feature_cols]
        
        # 透過受試者 ID 進行 Pair 合併
        merged = pd.merge(df_win, df_lose, on=id_col, suffixes=('_Win', '_Lose'))
        
        results = []
        def get_sig_label(p):
            if pd.isna(p): return ''
            if p < 0.001: return '***'
            if p < 0.01: return '**'
            if p < 0.05: return '*'
            return ''

        # 逐一針對每個特徵執行 Paired t-test
        for feat in features:
            col_win = f'{feat}_Win'
            col_lose = f'{feat}_Lose'
            
            if col_win not in merged.columns or col_lose not in merged.columns:
                continue
                
            sub = merged[[col_win, col_lose]].dropna()
            if len(sub) < 3: # 樣本數太少則跳過
                continue
                
            v_win = sub[col_win]
            v_lose = sub[col_lose]
            diff = v_win - v_lose
            
            # scipy 的 paired t-test
            t_stat, p_val = stats.ttest_rel(v_win, v_lose)
            
            results.append({
                'Feature': feat,
                'N': len(sub),
                'Mean_Win': v_win.mean(),
                'SD_Win': v_win.std(),
                'Mean_Lose': v_lose.mean(),
                'SD_Lose': v_lose.std(),
                'Mean_Diff (Win - Lose)': diff.mean(),
                'SD_Diff': diff.std(),
                'T_Statistic': t_stat,
                'P_Value': p_val,
                'Sig': get_sig_label(p_val)
            })
            
        if results:
            df_res = pd.DataFrame(results).sort_values('P_Value')
            output_path = file_path.parent / f"Paired_Ttest_Win_vs_Lose_{file_path.stem}.xlsx"
            df_res.to_excel(output_path, index=False)
            
            print(f"\n[Success] Saved to:\n{output_path}")
        else:
            print("警告：沒有找到足夠的有效特徵進行配對檢定。")

    except Exception as e:
        print(f"發生錯誤: {e}")

if __name__ == "__main__":
    win_lose_paired_ttest()