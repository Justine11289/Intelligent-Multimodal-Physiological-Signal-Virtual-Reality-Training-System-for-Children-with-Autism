import pandas as pd
import os
import glob
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import pearsonr

def find_actual_file(directory, keyword):
    """
    搜尋目錄中包含指定關鍵字的檔案（支援 .xlsx 或 .csv）
    """
    search_path = os.path.join(directory, "*.*")
    for file_path in glob.glob(search_path):
        filename = os.path.basename(file_path).lower()
        if keyword.lower() in filename:
            return file_path
    
    all_files = [os.path.basename(f) for f in glob.glob(search_path)]
    raise FileNotFoundError(
        f"Not found: {keyword}\n"
        f"Target directory: {directory}\n"
        f"Available files: {all_files}\n"
    )

def process_cross_modal_eeg_vs_others():
    current_code_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(current_code_dir))
    
    features_dir = os.path.join(project_root, "Features")
    bg_dir = r"C:\Users\User\Project\ASD\BG"
    base_output_dir = os.path.join(project_root, "Correlation/EEGvsOther")
    
    if not os.path.exists(base_output_dir):
        os.makedirs(base_output_dir)

    path_eeg = find_actual_file(features_dir, "EEG")
    path_em = find_actual_file(features_dir, "EM")
    path_hm = find_actual_file(features_dir, "HM")
    path_mapping = os.path.join(bg_dir, "ID_Mapping.csv")

    if not os.path.exists(path_mapping):
        raise FileNotFoundError(f"Not found: {path_mapping}")

    # 讀取各模態資料
    modalities_data = {
        "Primary": {
            "EEG": pd.read_excel(path_eeg, sheet_name="Level 1"),
            "EM": pd.read_excel(path_em, sheet_name="Level 1"),
            "HM": pd.read_excel(path_hm, sheet_name="Level 1")
        },
        "Challenge": {
            "EEG": pd.read_excel(path_eeg, sheet_name="Level 2"),
            "EM": pd.read_excel(path_em, sheet_name="Level 2"),
            "HM": pd.read_excel(path_hm, sheet_name="Level 2")
        }
    }
    df_mapping = pd.read_csv(path_mapping)
    df_mapping.columns = [" ".join(str(c).split()) for c in df_mapping.columns]

    target_channels = ["FC3", "FCz", "Pz", "Oz"]
    feature_categories = ["Power", "Amplitude", "Latency"]

    def clean_df(df):
        df.columns = [" ".join(str(c).split()) for c in df.columns]
        return df

    def run_pipeline(data_dict, group_label):
        for level_label, mods in data_dict.items():
            if group_label == "IndividualMode":
                sub_base = os.path.join(base_output_dir, level_label)
            else:
                sub_base = os.path.join(base_output_dir, group_label)

            pos_dir = os.path.join(sub_base, "Positive")
            neg_dir = os.path.join(sub_base, "Negative")
            for d in [pos_dir, neg_dir]:
                if not os.path.exists(d):
                    os.makedirs(d)

            df_eeg = clean_df(mods["EEG"])
            df_em = clean_df(mods["EM"])
            df_hm = clean_df(mods["HM"])

            all_rewards = df_eeg["Reward"].unique()

            for reward in all_rewards:
                # 準備 EEG 數據與篩選
                eeg_sub = df_eeg[df_eeg["Reward"] == reward]
                eeg_numeric = eeg_sub.select_dtypes(include=['number'])
                eeg_drop = [c for c in eeg_numeric.columns if any(x in c.lower() for x in ['no.', 'level', 'id'])]
                eeg_clean = eeg_numeric.drop(columns=eeg_drop, errors='ignore')
                
                eeg_ch_cols = [c for c in eeg_clean.columns if any(ch in c for ch in target_channels)]
                if not eeg_ch_cols:
                    continue
                
                eeg_sorted_cols = []
                for ch in target_channels:
                    ch_cols = [c for c in eeg_ch_cols if ch in c]
                    eeg_sorted_cols.extend(ch_cols)
                eeg_sorted_cols = [c for c in eeg_sorted_cols if c in eeg_clean.columns]
                
                # 保留 ID 欄位以便合併
                eeg_with_id = eeg_sub[['ID'] + eeg_sorted_cols].dropna(subset=['ID'])

                for other_name, df_other in [("EM", df_em), ("HM", df_hm)]:
                    other_sub = df_other[df_other["Reward"] == reward]
                    other_numeric = other_sub.select_dtypes(include=['number'])
                    other_drop = [c for c in other_numeric.columns if any(x in c.lower() for x in ['no.', 'level', 'id'])]
                    other_clean = other_numeric.drop(columns=other_drop, errors='ignore')
                    other_features = other_clean.columns.tolist()
                    
                    if not other_features:
                        continue
                    
                    other_with_id = other_sub[['ID'] + other_features].dropna(subset=['ID'])
                    
                    # 透過 ID 合併 EEG 與其他模態 (X軸: EM/HM, Y軸: EEG)
                    merged = pd.merge(eeg_with_id, other_with_id, on='ID', suffixes=('_EEG', '_Other'))
                    if len(merged) < 5:
                        continue

                    for category in feature_categories:
                        cat_y_cols = [c for c in eeg_sorted_cols if category.lower() in c.lower()]
                        if not cat_y_cols:
                            continue
                        
                        y_features = cat_y_cols          # Y軸: EEG 特徵
                        x_features = other_features       # X軸: EM 或 HM 特徵
                        
                        r_matrix = pd.DataFrame(np.zeros((len(y_features), len(x_features))), index=y_features, columns=x_features)
                        p_matrix = np.ones((len(y_features), len(x_features)))
                        significant_pairs = []

                        for i, y_feat in enumerate(y_features):
                            for j, x_feat in enumerate(x_features):
                                pair_data = merged[[y_feat, x_feat]].dropna()
                                
                                if len(pair_data) > 5 and pair_data[y_feat].nunique() > 1 and pair_data[x_feat].nunique() > 1:
                                    r_val, p_val = pearsonr(pair_data[y_feat], pair_data[x_feat])
                                    r_matrix.loc[y_feat, x_feat] = r_val
                                    p_matrix[i, j] = p_val
                                    
                                    if p_val < 0.05:
                                        significant_pairs.append({
                                            "Analysis": group_label,
                                            "Level": level_label,
                                            "Reward": reward,
                                            "Modality_X": other_name,
                                            "Category_Y": category,
                                            "EEG_Feature_Y": y_feat,
                                            "Other_Feature_X": x_feat,
                                            "r_value": round(r_val, 4),
                                            "p_value": round(p_val, 4),
                                            "N": len(pair_data)
                                        })

                        fig_w = max(8, min(20, len(x_features) * 0.45))
                        fig_h = max(6, min(16, len(y_features) * 0.45))

                        # --- Positive 熱力圖 ---
                        plt.figure(figsize=(fig_w, fig_h))
                        mask_pos = (p_matrix >= 0.05) | (r_matrix.values <= 0)
                        sns.heatmap(r_matrix, mask=mask_pos, cmap="Reds", vmin=0, vmax=1, annot=False, 
                                    xticklabels=True, yticklabels=True, cbar_kws={'label': f'Pearson r ({other_name} vs EEG, Pos, p<0.05)'})
                        plt.xlabel(f"{other_name}", fontsize=11, fontweight='bold')
                        plt.ylabel(f"EEG", fontsize=11, fontweight='bold')
                        plt.title(f"{level_label} - {reward} - EEG [{category}] vs {other_name} (Positive)", fontsize=11)
                        plt.xticks(rotation=45, ha='right')
                        plt.yticks(rotation=0)
                        plt.tight_layout()
                        plt.savefig(os.path.join(pos_dir, f"{level_label}_{reward}_EEG_{category}_vs_{other_name}_Positive.png"), dpi=300)
                        plt.close()

                        # --- Negative 熱力圖 ---
                        plt.figure(figsize=(fig_w, fig_h))
                        mask_neg = (p_matrix >= 0.05) | (r_matrix.values >= 0)
                        sns.heatmap(r_matrix, mask=mask_neg, cmap="Blues_r", vmin=-1, vmax=0, annot=False, 
                                    xticklabels=True, yticklabels=True, cbar_kws={'label': f'Pearson r ({other_name} vs EEG, Neg, p<0.05)'})
                        plt.xlabel(f"{other_name}", fontsize=11, fontweight='bold')
                        plt.ylabel(f"EEG", fontsize=11, fontweight='bold')
                        plt.title(f"{level_label} - {reward} - EEG [{category}] vs {other_name} (Negative)", fontsize=11)
                        plt.xticks(rotation=45, ha='right')
                        plt.yticks(rotation=0)
                        plt.tight_layout()
                        plt.savefig(os.path.join(neg_dir, f"{level_label}_{reward}_EEG_{category}_vs_{other_name}_Negative.png"), dpi=300)
                        plt.close()

                        if significant_pairs:
                            pd.DataFrame(significant_pairs).to_csv(
                                os.path.join(sub_base, f"{level_label}_{reward}_{other_name}_{category}_Significant.csv"), index=False
                            )

    # 1. 執行個別 Mode (Primary 與 Challenge)
    print("--- 正在處理 Primary 與 Challenge 的 EEG vs EM/HM 跨模態分析 ---")
    run_pipeline({
        "Primary": modalities_data["Primary"],
        "Challenge": modalities_data["Challenge"]
    }, "IndividualMode")

    # 2. 透過 ID_Mapping 進行跨 Mode 平均合併，並執行 Average 的跨模態分析
    print("--- 正在透過 ID Mapping 進行跨 Mode 平均合併與跨模態分析 (Average) ---")
    
    lv1_col = [c for c in df_mapping.columns if 'lv1' in c.lower()][0]
    lv2_col = [c for c in df_mapping.columns if 'lv2' in c.lower()][0]

    df_l1_eeg = clean_df(modalities_data["Primary"]["EEG"])
    df_l2_eeg = clean_df(modalities_data["Challenge"]["EEG"])
    df_l1_em = clean_df(modalities_data["Primary"]["EM"])
    df_l2_em = clean_df(modalities_data["Challenge"]["EM"])
    df_l1_hm = clean_df(modalities_data["Primary"]["HM"])
    df_l2_hm = clean_df(modalities_data["Challenge"]["HM"])

    avg_base = os.path.join(base_output_dir, "Average")
    avg_pos_dir = os.path.join(avg_base, "Positive")
    avg_neg_dir = os.path.join(avg_base, "Negative")
    for d in [avg_pos_dir, avg_neg_dir]:
        if not os.path.exists(d):
            os.makedirs(d)

    all_rewards = df_l1_eeg["Reward"].unique()

    for reward in all_rewards:
        avg_eeg_rows, avg_em_rows, avg_hm_rows = [], [], []

        for idx, row in df_mapping.iterrows():
            id_lv1, id_lv2 = row[lv1_col], row[lv2_col]
            
            # EEG 平均
            s1_eeg = df_l1_eeg[(df_l1_eeg['ID'] == id_lv1) & (df_l1_eeg['Reward'] == reward)]
            s2_eeg = df_l2_eeg[(df_l2_eeg['ID'] == id_lv2) & (df_l2_eeg['Reward'] == reward)]
            if not s1_eeg.empty and not s2_eeg.empty:
                num_cols = s1_eeg.select_dtypes(include=['number']).columns.tolist()
                drop_cols = [c for c in num_cols if any(x in c.lower() for x in ['no.', 'level', 'id'])]
                feat_cols = [c for c in num_cols if c not in drop_cols]
                mean_vals = (s1_eeg[feat_cols].iloc[0] + s2_eeg[feat_cols].iloc[0]) / 2.0
                mean_vals['ID'] = idx + 1
                mean_vals['Reward'] = reward
                avg_eeg_rows.append(mean_vals)

            # EM 平均
            s1_em = df_l1_em[(df_l1_em['ID'] == id_lv1) & (df_l1_em['Reward'] == reward)]
            s2_em = df_l2_em[(df_l2_em['ID'] == id_lv2) & (df_l2_em['Reward'] == reward)]
            if not s1_em.empty and not s2_em.empty:
                num_cols = s1_em.select_dtypes(include=['number']).columns.tolist()
                drop_cols = [c for c in num_cols if any(x in c.lower() for x in ['no.', 'level', 'id'])]
                feat_cols = [c for c in num_cols if c not in drop_cols]
                mean_vals = (s1_em[feat_cols].iloc[0] + s2_em[feat_cols].iloc[0]) / 2.0
                mean_vals['ID'] = idx + 1
                mean_vals['Reward'] = reward
                avg_em_rows.append(mean_vals)

            # HM 平均
            s1_hm = df_l1_hm[(df_l1_hm['ID'] == id_lv1) & (df_l1_hm['Reward'] == reward)]
            s2_hm = df_l2_hm[(df_l2_hm['ID'] == id_lv2) & (df_l2_hm['Reward'] == reward)]
            if not s1_hm.empty and not s2_hm.empty:
                num_cols = s1_hm.select_dtypes(include=['number']).columns.tolist()
                drop_cols = [c for c in num_cols if any(x in c.lower() for x in ['no.', 'level', 'id'])]
                feat_cols = [c for c in num_cols if c not in drop_cols]
                mean_vals = (s1_hm[feat_cols].iloc[0] + s2_hm[feat_cols].iloc[0]) / 2.0
                mean_vals['ID'] = idx + 1
                mean_vals['Reward'] = reward
                avg_hm_rows.append(mean_vals)

        if not avg_eeg_rows:
            continue

        avg_eeg_df = pd.DataFrame(avg_eeg_rows)
        avg_em_df = pd.DataFrame(avg_em_rows) if avg_em_rows else pd.DataFrame()
        avg_hm_df = pd.DataFrame(avg_hm_rows) if avg_hm_rows else pd.DataFrame()

        eeg_feat_cols = [c for c in avg_eeg_df.columns if c not in ['ID', 'Reward']]
        eeg_ch_cols = [c for c in eeg_feat_cols if any(ch in c for ch in target_channels)]
        if not eeg_ch_cols:
            continue
        
        eeg_sorted_cols = []
        for ch in target_channels:
            ch_cols = [c for c in eeg_ch_cols if ch in c]
            eeg_sorted_cols.extend(ch_cols)
        eeg_sorted_cols = [c for c in eeg_sorted_cols if c in avg_eeg_df.columns]

        eeg_with_id = avg_eeg_df[['ID'] + eeg_sorted_cols]

        for other_name, avg_other_df in [("EM", avg_em_df), ("HM", avg_hm_df)]:
            if avg_other_df.empty:
                continue
            other_feat_cols = [c for c in avg_other_df.columns if c not in ['ID', 'Reward']]
            if not other_feat_cols:
                continue
            
            other_with_id = avg_other_df[['ID'] + other_feat_cols]
            merged = pd.merge(eeg_with_id, other_with_id, on='ID', suffixes=('_EEG', '_Other'))
            if len(merged) < 5:
                continue

            for category in feature_categories:
                cat_y_cols = [c for c in eeg_sorted_cols if category.lower() in c.lower()]
                if not cat_y_cols:
                    continue
                
                y_features = cat_y_cols
                x_features = other_feat_cols

                r_matrix = pd.DataFrame(np.zeros((len(y_features), len(x_features))), index=y_features, columns=x_features)
                p_matrix = np.ones((len(y_features), len(x_features)))
                significant_pairs = []

                for i, y_feat in enumerate(y_features):
                    for j, x_feat in enumerate(x_features):
                        pair_data = merged[[y_feat, x_feat]].dropna()
                        
                        if len(pair_data) > 5 and pair_data[y_feat].nunique() > 1 and pair_data[x_feat].nunique() > 1:
                            r_val, p_val = pearsonr(pair_data[y_feat], pair_data[x_feat])
                            r_matrix.loc[y_feat, x_feat] = r_val
                            p_matrix[i, j] = p_val
                            
                            if p_val < 0.05:
                                significant_pairs.append({
                                    "Analysis_Type": "AveragedModes",
                                    "Reward": reward,
                                    "Modality_X": other_name,
                                    "Category_Y": category,
                                    "EEG_Feature_Y": y_feat,
                                    "Other_Feature_X": x_feat,
                                    "r_value": round(r_val, 4),
                                    "p_value": round(p_val, 4),
                                    "N": len(pair_data)
                                })

                fig_w = max(8, min(20, len(x_features) * 0.45))
                fig_h = max(6, min(16, len(y_features) * 0.45))

                # --- Average Positive ---
                plt.figure(figsize=(fig_w, fig_h))
                mask_pos = (p_matrix >= 0.05) | (r_matrix.values <= 0)
                sns.heatmap(r_matrix, mask=mask_pos, cmap="Reds", vmin=0, vmax=1, annot=False, 
                            xticklabels=True, yticklabels=True, cbar_kws={'label': f'Pearson r ({other_name} vs EEG, Pos, p<0.05)'})
                plt.xlabel(f"{other_name}", fontsize=11, fontweight='bold')
                plt.ylabel(f"EEG", fontsize=11, fontweight='bold')
                plt.title(f"AveragedModes - {reward} - EEG [{category}] vs {other_name} (Positive)", fontsize=11)
                plt.xticks(rotation=45, ha='right')
                plt.yticks(rotation=0)
                plt.tight_layout()
                plt.savefig(os.path.join(avg_pos_dir, f"AveragedModes_{reward}_EEG_{category}_vs_{other_name}_Positive.png"), dpi=300)
                plt.close()

                # --- Average Negative ---
                plt.figure(figsize=(fig_w, fig_h))
                mask_neg = (p_matrix >= 0.05) | (r_matrix.values >= 0)
                sns.heatmap(r_matrix, mask=mask_neg, cmap="Blues_r", vmin=-1, vmax=0, annot=False, 
                            xticklabels=True, yticklabels=True, cbar_kws={'label': f'Pearson r ({other_name} vs EEG, Neg, p<0.05)'})
                plt.xlabel(f"{other_name}", fontsize=11, fontweight='bold')
                plt.ylabel(f"EEG", fontsize=11, fontweight='bold')
                plt.title(f"AveragedModes - {reward} - EEG [{category}] vs {other_name} (Negative)", fontsize=11)
                plt.xticks(rotation=45, ha='right')
                plt.yticks(rotation=0)
                plt.tight_layout()
                plt.savefig(os.path.join(avg_neg_dir, f"AveragedModes_{reward}_EEG_{category}_vs_{other_name}_Negative.png"), dpi=300)
                plt.close()

                if significant_pairs:
                    pd.DataFrame(significant_pairs).to_csv(
                        os.path.join(avg_base, f"AveragedModes_{reward}_{other_name}_{category}_Significant.csv"), index=False
                    )

if __name__ == "__main__":
    process_cross_modal_eeg_vs_others()