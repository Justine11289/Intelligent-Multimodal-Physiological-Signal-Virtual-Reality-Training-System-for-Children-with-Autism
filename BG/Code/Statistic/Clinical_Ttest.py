import pandas as pd
import numpy as np
from scipy import stats
from pathlib import Path

def pre_post_paired_ttest():
    # 預設讀取 Clinical_Scale.xlsx，若檔案名稱不同可直接修改
    default_file = "Clinical_Scale.xlsx"
    file_input = input(f"請輸入臨床量表 Excel 檔案路徑 (預設為 {default_file}): ").strip()
    if not file_input:
        file_input = default_file
        
    file_path = Path(file_input.replace('"', '').replace("'", ""))
    
    if not file_path.exists():
        print(f"錯誤：找不到檔案於 {file_path}")
        return

    try:
        # 讀取 Excel 檔案的所有分頁
        excel_file = pd.ExcelFile(file_path)
        sheet_names = excel_file.sheet_names
        print(f"成功讀取 Excel 檔案，分頁清單: {sheet_names}")
        
        # 自動偵測包含 Pre 與 Post 的分頁
        pre_sheet = next((s for s in sheet_names if 'pre' in s.lower()), None)
        post_sheet = next((s for s in sheet_names if 'post' in s.lower()), None)
        
        if pre_sheet and post_sheet:
            print(f"自動偵測到前測分頁: '{pre_sheet}' 與後測分頁: '{post_sheet}'")
            # header=1 代表以第 2 列作為標題
            df_pre = pd.read_excel(excel_file, sheet_name=pre_sheet, header=1)
            df_post = pd.read_excel(excel_file, sheet_name=post_sheet, header=1)
        elif len(sheet_names) >= 2:
            print(f"未直接偵測到 Pre/Post 關鍵字，預設使用前兩個分頁：'{sheet_names[0]}' (Pre) 與 '{sheet_names[1]}' (Post)")
            df_pre = pd.read_excel(excel_file, sheet_name=sheet_names[0], header=1)
            df_post = pd.read_excel(excel_file, sheet_name=sheet_names[1], header=1)
        else:
            print("錯誤：Excel 檔案中的分頁數量少於兩個，無法進行配對。")
            return

        # 清理欄位名稱（去除前後空白或換行符號）
        df_pre.columns = [str(c).strip() for c in df_pre.columns]
        df_post.columns = [str(c).strip() for c in df_post.columns]

        # 自動偵測 ID 或姓名欄位
        id_candidates = ['ID', 'No.', 'user_id', 'Subject', 'Participant', '受試者編號', '編號', '小朋友姓名', '姓名']
        id_col_pre = next((col for col in id_candidates if col in df_pre.columns), df_pre.columns[0])
        id_col_post = next((col for col in id_candidates if col in df_post.columns), df_post.columns[0])
        
        print(f"使用前測 ID/姓名 欄位: '{id_col_pre}', 後測 ID/姓名 欄位: '{id_col_post}'")

        # 透過受試者 ID/姓名 將 Pre 與 Post 資料進行合併配對
        merged = pd.merge(df_pre, df_post, on=id_col_pre, suffixes=('_Pre', '_Post'))
        print(f"成功配對受試者人數 (N): {len(merged)}")
        
        if len(merged) == 0:
            print("錯誤：找不到相符的受試者 ID/姓名，無法進行配對。請檢查雙方欄位格式是否一致。")
            return

        # 篩選出兩邊皆有的數值量表項目（排除 ID、姓名、組別等非量表欄位）
        non_feature_cols = [id_col_pre, id_col_post, 'Name', '姓名', 'Group', '組別', '小朋友姓名', 'Primary', 'Challenge', 'Year', 'M/F']
        
        # 抓取雙方共同擁有的數值欄位，並「嚴格保留原本在 Excel 中的順序」
        features_pre = [col for col in df_pre.select_dtypes(include=[np.number]).columns if col not in non_feature_cols and not col.startswith('Unnamed')]
        features_post = [col for col in df_post.select_dtypes(include=[np.number]).columns if col not in non_feature_cols and not col.startswith('Unnamed')]
        
        # 依據 df_pre 的原始順序找出兩邊皆有的項目
        common_features = [f for f in df_pre.columns if f in features_pre and f in features_post]
        
        if not common_features:
            print("警告：在 Pre 與 Post 資料表中找不到名稱完全相同的量表項目欄位。")
            return

        print(f"共偵測到 {len(common_features)} 個量表項目進行配對檢定（將依循原始順序輸出）。")

        results = []
        def get_sig_label(p):
            if pd.isna(p): return ''
            if p < 0.001: return '***'
            if p < 0.01: return '**'
            if p < 0.05: return '*'
            return ''

        # 逐一針對每個量表項目執行 Paired t-test
        for feat in common_features:
            col_pre = f'{feat}_Pre'
            col_post = f'{feat}_Post'
            
            sub = merged[[col_pre, col_post]].dropna()
            if len(sub) < 3: # 樣本數小於 3 則跳過
                continue
                
            mean_pre = sub[col_pre].mean()
            std_pre = sub[col_pre].std()
            mean_post = sub[col_post].mean()
            std_post = sub[col_post].std()
            
            # 使用 SciPy 進行配對樣本 t 檢定
            t_stat, p_val = stats.ttest_rel(sub[col_pre], sub[col_post])
            
            results.append({
                'Scale_Item': feat,
                'N': len(sub),
                'Mean_Pre': mean_pre,
                'Std_Pre': std_pre,
                'Mean_Post': mean_post,
                'Std_Post': std_post,
                'Mean_Diff (Pre - Post)': mean_pre - mean_post,
                'T_Statistic': t_stat,
                'P_Value': p_val,
                'Sig': get_sig_label(p_val)
            })

        if results:
            # 建立 DataFrame（不進行 sort_values 排序，直接保留原始欄位順序）
            df_res = pd.DataFrame(results)
            output_path = file_path.parent / f"Paired_Ttest_Pre_vs_Post_{file_path.stem}.xlsx"
            df_res.to_excel(output_path, index=False)
            
            print(f"\n[成功] Pre 與 Post 配對 t 檢定結果已依照原始順序儲存至:\n{output_path}")
            print("\n檢定結果前幾筆預覽:")
            print(df_res.head(10).to_string(index=False))
        else:
            print("警告：沒有足夠的有效量表項目進行配對檢定。")

    except Exception as e:
        print(f"發生錯誤: {e}")

if __name__ == "__main__":
    pre_post_paired_ttest()