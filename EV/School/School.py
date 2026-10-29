import pandas as pd
import numpy as np
from scipy.stats import mannwhitneyu, wilcoxon
import os

# 1. 設定路徑
BASE_PATH = r"C:\Users\User\Project\ASD\EV\School"
INPUT_FILE = os.path.join(BASE_PATH, "Feature.xlsx")
OUTPUT_FILE = os.path.join(BASE_PATH, "Statistical_Analysis_Report_Final.xlsx")

def run_advanced_analysis():
    if not os.path.exists(INPUT_FILE):
        print(f"錯誤：找不到檔案 {INPUT_FILE}")
        return

    # 讀取 Excel 內所有的工作表
    excel_data = pd.read_excel(INPUT_FILE, sheet_name=None)
    
    # 準備寫入新的 Excel
    with pd.ExcelWriter(OUTPUT_FILE, engine='openpyxl') as writer:
        for sheet_name, df in excel_data.items():
            if "統計" in sheet_name: continue
            print(f"正在分析分頁: {sheet_name}...")
            
            # A. 資料清理與欄位識別
            df.columns = [str(c).strip() for c in df.columns]
            name_col = 'Name' if 'Name' in df.columns else 'Unnamed: 1'
            group_col = 'Label' if 'Label' in df.columns else 'Unnamed: 2'
            stage_col = 'Stage'
            
            # 排除非特徵欄位
            exclude = [name_col, group_col, stage_col, 'Unnamed: 0', 'Unnamed: 1', 'Unnamed: 2']
            features = [c for c in df.columns if c not in exclude and pd.api.types.is_numeric_dtype(df[c])]
            
            # 定義分析維度
            groups = ['Pre-school', 'School-age']
            stages = ['Pre', 'Post']
            has_pre_post = stage_col in df.columns and set(stages).issubset(df[stage_col].dropna().unique())

            sheet_results = []

            for feat in features:
                res = {'指標': feat}
                
                # --- 1. 描述性統計 (Mean, Std, n) ---
                for g in groups:
                    for s in (stages if has_pre_post else ['None']):
                        mask = (df[group_col] == g)
                        if has_pre_post:
                            mask &= (df[stage_col] == s)
                        
                        data = df[mask][feat].dropna()
                        suffix = f"_{s}" if has_pre_post else ""
                        res[f"{g}{suffix}_Mean"] = data.mean()
                        res[f"{g}{suffix}_Std"] = data.std()
                        res[f"{g}{suffix}_有效n"] = len(data)

                # --- 2. 組內差異 P (Wilcoxon - 人名配對) ---
                if has_pre_post:
                    for g in groups:
                        sub_df = df[df[group_col] == g]
                        # 核心邏輯：依 Name 配對 Pre/Post
                        pivoted = sub_df.pivot_table(index=name_col, columns=stage_col, values=feat).dropna(subset=['Pre', 'Post'])
                        res[f"組內配對數({g})"] = len(pivoted)
                        if len(pivoted) >= 3:
                            try:
                                _, p_w = wilcoxon(pivoted['Pre'], pivoted['Post'])
                                res[f"組內進步p({g})"] = p_w
                            except:
                                res[f"組內進步p({g})"] = np.nan
                        else:
                            res[f"組內進步p({g})"] = np.nan

                # --- 3. 組間差異 P (Mann-Whitney U) ---
                if has_pre_post:
                    for s in stages:
                        d1 = df[(df[group_col] == groups[0]) & (df[stage_col] == s)][feat].dropna()
                        d2 = df[(df[group_col] == groups[1]) & (df[stage_col] == s)][feat].dropna()
                        if len(d1) > 0 and len(d2) > 0:
                            _, p_u = mannwhitneyu(d1, d2)
                            res[f"組間差異p({s})"] = p_u
                else:
                    # 無前後測時直接比兩組
                    d1 = df[df[group_col] == groups[0]][feat].dropna()
                    d2 = df[df[group_col] == groups[1]][feat].dropna()
                    if len(d1) > 0 and len(d2) > 0:
                        _, p_u = mannwhitneyu(d1, d2)
                        res["組間差異p(唯一)"] = p_u

                sheet_results.append(res)

            # 將該分頁結果轉為 DataFrame 並寫入 Excel
            if sheet_results:
                pd.DataFrame(sheet_results).to_excel(writer, sheet_name=sheet_name, index=False)

    print(f"\n[成功] 完整分析報告已生成：{OUTPUT_FILE}")

if __name__ == "__main__":
    run_advanced_analysis()