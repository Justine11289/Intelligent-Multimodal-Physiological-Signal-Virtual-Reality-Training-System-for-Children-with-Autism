import pandas as pd
import os
import glob
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import pearsonr

def find_actual_file(directory, keyword):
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

def process_reward_cross_comparison_plots():
    current_code_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(current_code_dir))
    
    features_dir = os.path.join(project_root, "Features")
    bg_dir = r"C:\Users\User\Project\ASD\BG"
    base_output_dir = os.path.join(project_root, "Correlation/EEG")
    
    if not os.path.exists(base_output_dir):
        os.makedirs(base_output_dir)

    path_eeg = find_actual_file(features_dir, "EEG")
    path_mapping = os.path.join(bg_dir, "ID_Mapping.csv")

    if not os.path.exists(path_mapping):
        raise FileNotFoundError(f"Not found: {path_mapping}")

    df_level1 = pd.read_excel(path_eeg, sheet_name="Level 1")
    df_level2 = pd.read_excel(path_eeg, sheet_name="Level 2")
    df_mapping = pd.read_csv(path_mapping)

    df_level1.columns = [" ".join(str(c).split()) for c in df_level1.columns]
    df_level2.columns = [" ".join(str(c).split()) for c in df_level2.columns]
    df_mapping.columns = [" ".join(str(c).split()) for c in df_mapping.columns]

    target_channels = ["FC3", "FCz", "Pz", "Oz"]
    feature_categories = ["Power", "Amplitude", "Latency"]

    # 調整配對：讓 Social 固定在 Y (rB)，若沒有 Social 則換成 Monetary 在 Y
    # 格式: (rA -> X軸, rB -> Y軸)
    reward_pairs = [
        ("Monetary", "Social"),   # X: Monetary, Y: Social
        ("Neutral", "Social"),    # X: Neutral, Y: Social
        ("Neutral", "Monetary")   # X: Neutral, Y: Monetary (遞補方案)
    ]

    def process_and_plot(data_dict):
        for level_label, df in data_dict.items():
            level_output_dir = os.path.join(base_output_dir, level_label)
            pos_dir = os.path.join(level_output_dir, "Positive")
            neg_dir = os.path.join(level_output_dir, "Negative")
            
            for d in [pos_dir, neg_dir]:
                if not os.path.exists(d):
                    os.makedirs(d)

            for category in feature_categories:
                num_df = df.select_dtypes(include=['number'])
                cols_to_drop = [c for c in num_df.columns if any(x in c.lower() for x in ['no.', 'level', 'id'])]
                feat_df = num_df.drop(columns=cols_to_drop, errors='ignore')
                
                ch_cols = [c for c in feat_df.columns if any(ch in c for ch in target_channels) and category.lower() in c.lower()]
                if not ch_cols:
                    continue

                sorted_cols = []
                for ch in target_channels:
                    matched = [c for c in ch_cols if ch in c]
                    sorted_cols.extend(matched)
                sorted_cols = [c for c in sorted_cols if c in feat_df.columns]
                if len(sorted_cols) <= 1:
                    continue

                for rA, rB in reward_pairs:
                    df_A = df[df["Reward"] == rA][['ID'] + sorted_cols].dropna()
                    df_B = df[df["Reward"] == rB][['ID'] + sorted_cols].dropna()
                    
                    merged = pd.merge(df_A, df_B, on='ID', suffixes=('_X', '_Y'))
                    if len(merged) < 5:
                        continue

                    r_matrix = pd.DataFrame(np.zeros((len(sorted_cols), len(sorted_cols))), index=sorted_cols, columns=sorted_cols)
                    p_matrix = np.ones((len(sorted_cols), len(sorted_cols)))
                    significant_pairs = []

                    for i, y_feat in enumerate(sorted_cols):
                        for j, x_feat in enumerate(sorted_cols):
                            x_col = f"{x_feat}_X"
                            y_col = f"{y_feat}_Y"
                            
                            pair_data = merged[[x_col, y_col]].dropna()
                            if len(pair_data) > 5 and pair_data[x_col].nunique() > 1 and pair_data[y_col].nunique() > 1:
                                r_val, p_val = pearsonr(pair_data[x_col], pair_data[y_col])
                                r_matrix.loc[y_feat, x_feat] = r_val
                                p_matrix[i, j] = p_val
                                
                                if p_val < 0.05:
                                    significant_pairs.append({
                                        "Level": level_label,
                                        "Comparison": f"{rB}_vs_{rA}",
                                        "Category": category,
                                        "Feature_X (X: " + rA + ")": x_feat,
                                        "Feature_Y (Y: " + rB + ")": y_feat,
                                        "r_value": round(r_val, 4),
                                        "p_value": round(p_val, 4),
                                        "N": len(pair_data)
                                    })

                    fig_size = max(8, min(18, len(sorted_cols) * 0.45))

                    # --- Positive 熱力圖 (Y軸: rB, X軸: rA) ---
                    plt.figure(figsize=(fig_size, fig_size * 0.85))
                    mask_pos = (p_matrix >= 0.05) | (r_matrix.values <= 0)
                    sns.heatmap(r_matrix, mask=mask_pos, cmap="Reds", vmin=0, vmax=1, annot=False, 
                                xticklabels=True, yticklabels=True, cbar_kws={'label': f'Pearson r ({rB} vs {rA}, Pos, p<0.05)'})
                    plt.xlabel(f"{rA}", fontsize=11, fontweight='bold')
                    plt.ylabel(f"{rB}", fontsize=11, fontweight='bold')
                    plt.title(f"{level_label} - {rB} (Y) vs {rA} (X) - EEG [{category}] (Positive)", fontsize=11)
                    plt.xticks(rotation=45, ha='right')
                    plt.yticks(rotation=0)
                    plt.tight_layout()
                    plt.savefig(os.path.join(pos_dir, f"{level_label}_{rB}_vs_{rA}_EEG_{category}_Positive.png"), dpi=300)
                    plt.close()

                    # --- Negative 熱力圖 (Y軸: rB, X軸: rA) ---
                    plt.figure(figsize=(fig_size, fig_size * 0.85))
                    mask_neg = (p_matrix >= 0.05) | (r_matrix.values >= 0)
                    sns.heatmap(r_matrix, mask=mask_neg, cmap="Blues_r", vmin=-1, vmax=0, annot=False, 
                                xticklabels=True, yticklabels=True, cbar_kws={'label': f'Pearson r ({rB} vs {rA}, Neg, p<0.05)'})
                    plt.xlabel(f"{rA}", fontsize=11, fontweight='bold')
                    plt.ylabel(f"{rB}", fontsize=11, fontweight='bold')
                    plt.title(f"{level_label} - {rB} (Y) vs {rA} (X) - EEG [{category}] (Negative)", fontsize=11)
                    plt.xticks(rotation=45, ha='right')
                    plt.yticks(rotation=0)
                    plt.tight_layout()
                    plt.savefig(os.path.join(neg_dir, f"{level_label}_{rB}_vs_{rA}_EEG_{category}_Negative.png"), dpi=300)
                    plt.close()

                    if significant_pairs:
                        pd.DataFrame(significant_pairs).to_csv(
                            os.path.join(level_output_dir, f"{level_label}_{rB}_vs_{rA}_{category}_Significant.csv"), index=False
                        )

    print("--- 正在處理 Primary 與 Challenge 的獎勵機制交叉相關分析 ---")
    process_and_plot({"Primary": df_level1, "Challenge": df_level2})

    print("--- 正在透過 ID Mapping 進行跨 Mode 平均合併與交叉相關分析 ---")
    
    average_output_dir = os.path.join(base_output_dir, "Average")
    avg_pos_dir = os.path.join(average_output_dir, "Positive")
    avg_neg_dir = os.path.join(average_output_dir, "Negative")
    
    for d in [avg_pos_dir, avg_neg_dir]:
        if not os.path.exists(d):
            os.makedirs(d)

    lv1_col = [c for c in df_mapping.columns if 'lv1' in c.lower()][0]
    lv2_col = [c for c in df_mapping.columns if 'lv2' in c.lower()][0]

    all_rewards = df_level1["Reward"].unique()
    average_excel_path = os.path.join(average_output_dir, "Average_Data_Summary.xlsx")
    
    avg_data_by_reward = {}

    with pd.ExcelWriter(average_excel_path, engine='openpyxl') as writer:
        for reward in all_rewards:
            average_rows = []
            for idx, row in df_mapping.iterrows():
                id_lv1 = row[lv1_col]
                id_lv2 = row[lv2_col]
                
                sub_lv1 = df_level1[(df_level1['ID'] == id_lv1) & (df_level1['Reward'] == reward)]
                sub_lv2 = df_level2[(df_level2['ID'] == id_lv2) & (df_level2['Reward'] == reward)]
                
                if not sub_lv1.empty and not sub_lv2.empty:
                    numeric_cols = sub_lv1.select_dtypes(include=['number']).columns.tolist()
                    cols_to_drop = [c for c in numeric_cols if any(x in c.lower() for x in ['no.', 'level', 'id'])]
                    feat_cols = [c for c in numeric_cols if c not in cols_to_drop]
                    
                    mean_vals = (sub_lv1[feat_cols].iloc[0] + sub_lv2[feat_cols].iloc[0]) / 2.0
                    mean_vals['ID'] = idx + 1
                    mean_vals['Reward'] = reward
                    average_rows.append(mean_vals)

            if average_rows:
                avg_df = pd.DataFrame(average_rows)
                avg_df.to_excel(writer, sheet_name=str(reward)[:31], index=False)
                avg_data_by_reward[reward] = avg_df

    avg_full_list = []
    for r_name, sheet_df in avg_data_by_reward.items():
        avg_full_list.append(sheet_df)
    
    if avg_full_list:
        avg_master_df = pd.concat(avg_full_list, ignore_index=True)

        for category in feature_categories:
            feat_cols = [c for c in avg_master_df.columns if c not in ['ID', 'Reward']]
            ch_cols = [c for c in feat_cols if any(ch in c for ch in target_channels) and category.lower() in c.lower()]
            if not ch_cols:
                continue

            sorted_cols = []
            for ch in target_channels:
                matched = [c for c in ch_cols if ch in c]
                sorted_cols.extend(matched)
            sorted_cols = [c for c in sorted_cols if c in avg_master_df.columns]
            if len(sorted_cols) <= 1:
                continue

            for rA, rB in reward_pairs:
                df_A = avg_master_df[avg_master_df["Reward"] == rA][['ID'] + sorted_cols].dropna()
                df_B = avg_master_df[avg_master_df["Reward"] == rB][['ID'] + sorted_cols].dropna()
                
                merged = pd.merge(df_A, df_B, on='ID', suffixes=('_X', '_Y'))
                if len(merged) < 5:
                    continue

                r_matrix = pd.DataFrame(np.zeros((len(sorted_cols), len(sorted_cols))), index=sorted_cols, columns=sorted_cols)
                p_matrix = np.ones((len(sorted_cols), len(sorted_cols)))
                significant_pairs = []

                for i, y_feat in enumerate(sorted_cols):
                    for j, x_feat in enumerate(sorted_cols):
                        x_col = f"{x_feat}_X"
                        y_col = f"{y_feat}_Y"
                        
                        pair_data = merged[[x_col, y_col]].dropna()
                        if len(pair_data) > 5 and pair_data[x_col].nunique() > 1 and pair_data[y_col].nunique() > 1:
                            r_val, p_val = pearsonr(pair_data[x_col], pair_data[y_col])
                            r_matrix.loc[y_feat, x_feat] = r_val
                            p_matrix[i, j] = p_val
                            
                            if p_val < 0.05:
                                significant_pairs.append({
                                    "Analysis_Type": "Average",
                                    "Comparison": f"{rB}_vs_{rA}",
                                    "Category": category,
                                    "Feature_X (X: " + rA + ")": x_feat,
                                    "Feature_Y (Y: " + rB + ")": y_feat,
                                    "r_value": round(r_val, 4),
                                    "p_value": round(p_val, 4),
                                    "N": len(pair_data)
                                })

                fig_size = max(8, min(18, len(sorted_cols) * 0.45))

                # --- Average Positive ---
                plt.figure(figsize=(fig_size, fig_size * 0.85))
                mask_pos = (p_matrix >= 0.05) | (r_matrix.values <= 0)
                sns.heatmap(r_matrix, mask=mask_pos, cmap="Reds", vmin=0, vmax=1, annot=False, 
                            xticklabels=True, yticklabels=True, cbar_kws={'label': f'Pearson r ({rB} vs {rA}, Pos, p<0.05)'})
                plt.xlabel(f"{rA}", fontsize=11, fontweight='bold')
                plt.ylabel(f"{rB}", fontsize=11, fontweight='bold')
                plt.title(f"Average - {rB} (Y) vs {rA} (X) - EEG [{category}] (Positive)", fontsize=11)
                plt.xticks(rotation=45, ha='right')
                plt.yticks(rotation=0)
                plt.tight_layout()
                plt.savefig(os.path.join(avg_pos_dir, f"Average_{rB}_vs_{rA}_EEG_{category}_Positive.png"), dpi=300)
                plt.close()

                # --- Average Negative ---
                plt.figure(figsize=(fig_size, fig_size * 0.85))
                mask_neg = (p_matrix >= 0.05) | (r_matrix.values >= 0)
                sns.heatmap(r_matrix, mask=mask_neg, cmap="Blues_r", vmin=-1, vmax=0, annot=False, 
                            xticklabels=True, yticklabels=True, cbar_kws={'label': f'Pearson r ({rB} vs {rA}, Neg, p<0.05)'})
                plt.xlabel(f"{rA}", fontsize=11, fontweight='bold')
                plt.ylabel(f"{rB}", fontsize=11, fontweight='bold')
                plt.title(f"Average - {rB} (Y) vs {rA} (X) - EEG [{category}] (Negative)", fontsize=11)
                plt.xticks(rotation=45, ha='right')
                plt.yticks(rotation=0)
                plt.tight_layout()
                plt.savefig(os.path.join(avg_neg_dir, f"Average_{rB}_vs_{rA}_EEG_{category}_Negative.png"), dpi=300)
                plt.close()

                if significant_pairs:
                    pd.DataFrame(significant_pairs).to_csv(
                        os.path.join(average_output_dir, f"Average_{rB}_vs_{rA}_{category}_Significant.csv"), index=False
                    )

if __name__ == "__main__":
    process_reward_cross_comparison_plots()