import os
import re
import numpy as np
import pandas as pd
from scipy import stats
from pathlib import Path
from itertools import combinations

def statistical_analysis():
    # 1. Define distinct paths for the Features folder and the ID Mapping file
    base_dir = Path(r"C:\Users\User\Project\ASD\BG\Features")
    excel_path = base_dir / "GameResult.xlsx"
    
    # Updated: Points directly to the root folder where ID_Mapping.csv is located
    mapping_path = Path(r"C:\Users\User\Project\ASD\BG\ID_Mapping.csv")
    
    # Validate core file existence
    if not excel_path.exists():
        print(f"Error: Excel file not found at -> {excel_path.absolute()}")
        return
    if not mapping_path.exists():
        print(f"Error: ID Mapping file not found at -> {mapping_path.absolute()}")
        return


    try:
        # 2. Parse Subject Mapping Schema
        df_mapping = pd.read_csv(mapping_path)

        # 3. Inspect and match targeted Excel Level sheets
        excel_file = pd.ExcelFile(excel_path)
        sheet_names = excel_file.sheet_names
        
        sheet1_name = next((s for s in sheet_names if 'level 1' in s.lower() or 'lv1' in s.lower()), None)
        sheet2_name = next((s for s in sheet_names if 'level 2' in s.lower() or 'lv2' in s.lower()), None)

        if not sheet1_name or not sheet2_name:
            print(f"Error: Required sheets (Lv1/Lv2) not matched in workbook. Available: {sheet_names}")
            return

        df_lv1 = pd.read_excel(excel_file, sheet_name=sheet1_name)
        df_lv2 = pd.read_excel(excel_file, sheet_name=sheet2_name)
        
        # Clean trailing whitespaces from headers
        df_lv1.columns = df_lv1.columns.str.strip()
        df_lv2.columns = df_lv2.columns.str.strip()

        # 4. Automatically filter target statistical features
        id_cols = ['No.', 'Level', 'ID', 'user_id', 'event_name', 'Timestamp']
        numeric_cols = df_lv1.select_dtypes(include=[np.number]).columns
        features = [f for f in numeric_cols if f in df_lv2.columns and f not in id_cols]

        def get_sig_label(p):
            if pd.isna(p): return ''
            if p < 0.001: return '***'
            if p < 0.01: return '**'
            if p < 0.05: return '*'
            return 'ns'

        results_lv_diff = []
        
        # Step A: Connect Level 1 Subject IDs to the mapping dataset reference
        m1 = pd.merge(df_lv1, df_mapping, left_on='ID', right_on='Lv1')
        
        # Step B: Connect mapped records to Level 2 Subject IDs
        if 'event_name' in df_lv1.columns and 'event_name' in df_lv2.columns:
            merged_levels = pd.merge(m1, df_lv2, left_on=['Lv2', 'event_name'], right_on=['ID', 'event_name'], suffixes=('_Lv1', '_Lv2'))
            unique_events = merged_levels['event_name'].unique()
        else:
            merged_levels = pd.merge(m1, df_lv2, left_on='Lv2', right_on='ID', suffixes=('_Lv1', '_Lv2'))
            unique_events = [None] 

        for event in unique_events:
            if event is not None:
                subset = merged_levels[merged_levels['event_name'] == event]
            else:
                subset = merged_levels
                
            if len(subset) < 3: continue
            
            for feat in features:
                v1, v2 = subset[f'{feat}_Lv1'].dropna(), subset[f'{feat}_Lv2'].dropna()
                common = v1.index.intersection(v2.index)
                if len(common) < 3: continue
                
                mean_1 = v1.loc[common].mean()
                mean_2 = v2.loc[common].mean()
                
                # Check for zero variance to avoid standard error runtime execution calculation errors (e.g., numOfCoin)
                if v1.loc[common].std() == 0 and v2.loc[common].std() == 0:
                    t, p = 0.0, 1.0
                    sig_label = 'ns (No variance)'
                else:
                    t, p = stats.ttest_rel(v2.loc[common], v1.loc[common])
                    sig_label = get_sig_label(p)
                
                results_lv_diff.append({
                    'Comparison': 'Lv1 vs Lv2', 
                    'Event/Level': event if event is not None else 'All Data', 
                    'Feature': feat,
                    'N': len(common), 
                    'Mean_1 (Lv1)': mean_1, 
                    'Mean_2 (Lv2)': mean_2,
                    'Mean_Diff (Lv2-Lv1)': mean_2 - mean_1, 
                    't_statistic': t,
                    'P_Value': p, 
                    'Sig': sig_label
                })

        results_event_diff = []
        if 'event_name' in df_lv1.columns:
            for level_label, df_target in [('Lv1', df_lv1), ('Lv2', df_lv2)]:
                all_events = df_target['event_name'].unique()
                for ev1, ev2 in combinations(all_events, 2):
                    d1 = df_target[df_target['event_name'] == ev1]
                    d2 = df_target[df_target['event_name'] == ev2]
                    
                    # Merge on consistent ID string within the same session
                    pair_df = pd.merge(d1, d2, on='ID', suffixes=('_E1', '_E2'))
                    if len(pair_df) < 3: continue
                    
                    for feat in features:
                        v1, v2 = pair_df[f'{feat}_E1'].dropna(), pair_df[f'{feat}_E2'].dropna()
                        common = v1.index.intersection(v2.index)
                        if len(common) < 3: continue
                        
                        mean_e1 = v1.loc[common].mean()
                        mean_e2 = v2.loc[common].mean()
                        
                        if v1.loc[common].std() == 0 and v2.loc[common].std() == 0:
                            t, p = 0.0, 1.0
                            sig_label = 'ns (No variance)'
                        else:
                            t, p = stats.ttest_rel(v2.loc[common], v1.loc[common])
                            sig_label = get_sig_label(p)
                        
                        results_event_diff.append({
                            'Level': level_label, 
                            'Comparison': f'{ev1} vs {ev2}', 
                            'Feature': feat,
                            'N': len(common), 
                            'Mean_E1': mean_e1, 
                            'Mean_E2': mean_e2,
                            'Mean_Diff (E2-E1)': mean_e2 - mean_e1,
                            't_statistic': t,
                            'P_Value': p, 
                            'Sig': sig_label
                        })

        # 5. Export Report
        output_path = base_dir / f"Paired_Analysis_{excel_path.stem}.xlsx"
        with pd.ExcelWriter(output_path) as writer:
            pd.DataFrame(results_lv_diff).to_excel(writer, sheet_name='Between_Levels', index=False)
            if results_event_diff:
                pd.DataFrame(results_event_diff).to_excel(writer, sheet_name='Between_Events', index=False)

    except Exception as e:
        print(f"Script execution crash error: {e}")

if __name__ == "__main__":
    statistical_analysis()