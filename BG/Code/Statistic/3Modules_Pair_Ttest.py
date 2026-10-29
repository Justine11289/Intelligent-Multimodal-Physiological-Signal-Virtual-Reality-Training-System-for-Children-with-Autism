import pandas as pd
import numpy as np
from scipy import stats
from pathlib import Path
from itertools import combinations

def statistical_analysis():
    # 1. 取得檔案路徑
    file_input = input("Enter the full path of your Excel file: ").strip()
    file_path = Path(file_input.replace('"', '').replace("'", ""))
    
    if not file_path.exists():
        print(f"Error: File not found at {file_path}")
        return

    try:
        excel_file = pd.ExcelFile(file_path)
        sheet_names = excel_file.sheet_names
        
        # 自動識別 Lv1 與 Lv2 的工作表
        sheet1_name = next((s for s in sheet_names if '1' in s), None)
        sheet2_name = next((s for s in sheet_names if '2' in s), None)

        if not sheet1_name or not sheet2_name:
            print(f"Error: Required sheets (Lv1/Lv2) not found. Found: {sheet_names}")
            return

        df_lv1 = pd.read_excel(excel_file, sheet_name=sheet1_name)
        df_lv2 = pd.read_excel(excel_file, sheet_name=sheet2_name)
        
        # 標準化欄位名稱：去除多餘空白，確保 EEG Amplitude 等特徵能正確對應
        df_lv1.columns = df_lv1.columns.str.replace(r'\s+', ' ', regex=True).str.strip()
        df_lv2.columns = df_lv2.columns.str.replace(r'\s+', ' ', regex=True).str.strip()
        
        id_cols = ['No.', 'Level', 'ID', 'user_id', 'Reward', 'Timestamp']
        numeric_cols = df_lv1.select_dtypes(include=[np.number]).columns
        
        # 完整納入所有數值欄位（包含 EEG Amplitude 振幅、Latency 潛伏期、Band Power 頻帶功率等）
        features = [f for f in numeric_cols if f in df_lv2.columns and f not in id_cols]

        def get_sig_label(p):
            if pd.isna(p): return ''
            if p < 0.001: return '***'
            if p < 0.01: return '**'
            if p < 0.05: return '*'
            return ''

        results_lv_diff = []
        results_event_diff = []

        # 3. [Between Levels] 同一事件，不同等級比較 (含 Mean 與 SD)
        merged_levels = pd.merge(df_lv1, df_lv2, on=['No.', 'Reward'], suffixes=('_Lv1', '_Lv2'))
        for event in merged_levels['Reward'].unique():
            subset = merged_levels[merged_levels['Reward'] == event]
            for feat in features:
                v1, v2 = subset[f'{feat}_Lv1'], subset[f'{feat}_Lv2']
                t, p = stats.ttest_rel(v2, v1)
                diff = v2 - v1
                results_lv_diff.append({
                    'Comparison': 'Lv1 vs Lv2', 'Event/Level': event, 'Feature': feat,
                    'N': len(v1), 
                    'Mean_1 (Lv1)': v1.mean(), 'SD_1 (Lv1)': v1.std(),
                    'Mean_2 (Lv2)': v2.mean(), 'SD_2 (Lv2)': v2.std(),
                    'Mean_Diff (Lv2-Lv1)': diff.mean(), 'SD_Diff': diff.std(),
                    'P_Value': p, 'Sig': get_sig_label(p)
                })

        # 4. [Between Events] 
        for level_label, df_target in [('Lv1', df_lv1), ('Lv2', df_lv2)]:
            
            # 4.1 三個核心獎勵 (Social, Neutral, Monetary)：要求三者皆有的 ID 進行兩兩比較 (含 Mean 與 SD)
            target_events_3 = {'Social', 'Neutral', 'Monetary'}
            df_subset_3 = df_target[df_target['Reward'].isin(target_events_3)]
            
            if not df_subset_3.empty:
                valid_ids_3 = df_subset_3.groupby('No.')['Reward'].apply(
                    lambda x: target_events_3.issubset(set(x))
                )
                valid_ids_3 = valid_ids_3[valid_ids_3].index
                df_final_3 = df_subset_3[df_subset_3['No.'].isin(valid_ids_3)]
                
                for ev1, ev2 in combinations(target_events_3, 2):
                    d1 = df_final_3[df_final_3['Reward'] == ev1].set_index('No.')
                    d2 = df_final_3[df_final_3['Reward'] == ev2].set_index('No.')
                    common_ids = d1.index.intersection(d2.index)
                    
                    if len(common_ids) > 0:
                        for feat in features:
                            v1, v2 = d1.loc[common_ids, feat], d2.loc[common_ids, feat]
                            t, p = stats.ttest_rel(v2, v1)
                            diff = v2 - v1
                            results_event_diff.append({
                                'Level': level_label, 'Comparison': f'{ev1} vs {ev2}', 'Feature': feat,
                                'N': len(common_ids), 
                                'Mean_E1': v1.mean(), 'SD_E1': v1.std(),
                                'Mean_E2': v2.mean(), 'SD_E2': v2.std(),
                                'Mean_Diff (E2-E1)': diff.mean(), 'SD_Diff': diff.std(),
                                'P_Value': p, 'Sig': get_sig_label(p)
                            })

            # 4.2 Wanting vs Monetary：必須確保同時具備 Social, Neutral, Monetary, Wanting 四者時才進行比對 (含 Mean 與 SD)
            target_events_4 = {'Social', 'Neutral', 'Monetary', 'Wanting'}
            df_subset_4 = df_target[df_target['Reward'].isin(target_events_4)]
            
            if not df_subset_4.empty:
                valid_ids_4 = df_subset_4.groupby('No.')['Reward'].apply(
                    lambda x: target_events_4.issubset(set(x))
                )
                valid_ids_4 = valid_ids_4[valid_ids_4].index
                df_final_4 = df_subset_4[df_subset_4['No.'].isin(valid_ids_4)]
                
                if not df_final_4.empty:
                    d1 = df_final_4[df_final_4['Reward'] == 'Wanting'].set_index('No.')
                    d2 = df_final_4[df_final_4['Reward'] == 'Monetary'].set_index('No.')
                    common_ids = d1.index.intersection(d2.index)
                    
                    if len(common_ids) > 0:
                        for feat in features:
                            v1, v2 = d1.loc[common_ids, feat], d2.loc[common_ids, feat]
                            t, p = stats.ttest_rel(v2, v1)
                            diff = v2 - v1
                            results_event_diff.append({
                                'Level': level_label, 'Comparison': 'Wanting vs Monetary', 'Feature': feat,
                                'N': len(common_ids), 
                                'Mean_E1': v1.mean(), 'SD_E1': v1.std(),
                                'Mean_E2': v2.mean(), 'SD_E2': v2.std(),
                                'Mean_Diff (E2-E1)': diff.mean(), 'SD_Diff': diff.std(),
                                'P_Value': p, 'Sig': get_sig_label(p)
                            })

        # 5. 輸出結果至 Excel
        output_path = file_path.parent / f"Paired_Analysis_{file_path.stem}.xlsx"
        with pd.ExcelWriter(output_path) as writer:
            pd.DataFrame(results_lv_diff).to_excel(writer, sheet_name='Between_Levels', index=False)
            pd.DataFrame(results_event_diff).to_excel(writer, sheet_name='Between_Events', index=False)
            
        print(f"Saved at: {output_path}")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    statistical_analysis()