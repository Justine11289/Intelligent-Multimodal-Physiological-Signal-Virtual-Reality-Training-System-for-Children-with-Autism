import pandas as pd
import numpy as np
import os

from sklearn.model_selection import StratifiedKFold, GridSearchCV
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.pipeline import make_pipeline
from sklearn.metrics import accuracy_score, precision_recall_fscore_support

# ==========================================
# 0. 路徑與超參數搜尋範圍設定區
# ==========================================
DATA_DIR = r"C:\Users\User\Project\ASD\BG\Features"
OUTPUT_DIR = r"C:\Users\User\Project\ASD\BG\ML"

os.makedirs(OUTPUT_DIR, exist_ok=True)

TARGET_SHEETS = ["Level 1", "Level 2"]  

# 超參數網格搜尋範圍
RF_PARAM_GRID = {
    'randomforestclassifier__n_estimators': [100, 150],
    'randomforestclassifier__max_depth': [4, 8],
    'randomforestclassifier__min_samples_split': [2, 5]
}

XGB_PARAM_GRID = {
    'xgbclassifier__n_estimators': [100, 150],
    'xgbclassifier__learning_rate': [0.05, 0.1],
    'xgbclassifier__max_depth': [3, 5]
}

print("=== 1. 正在讀取 Excel 檔案與各分頁資料 ===")
eeg_path = os.path.join(DATA_DIR, 'EEG_Features.xlsx')
em_path  = os.path.join(DATA_DIR, 'EM_Features.xlsx')
hm_path  = os.path.join(DATA_DIR, 'HM_Features.xlsx')

try:
    eeg_sheets = pd.read_excel(eeg_path, sheet_name=None)
    em_sheets  = pd.read_excel(em_path, sheet_name=None)
    hm_sheets  = pd.read_excel(hm_path, sheet_name=None)
except FileNotFoundError as e:
    print(f"檔案讀取失敗，請檢查路徑：{e}")
    exit()

pairwise_comparisons = [
    ('Social', 'Monetary'),
    ('Social', 'Neutral'),
    ('Neutral', 'Monetary')
]

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
EXCLUDE_COLS = ['No.', 'Level', 'ID', 'Reward']

MODALITY_COMBINATIONS = {
    'EEG': ['EEG'],
    'EM': ['EM'],
    'HM': ['HM'],
    'EEG + EM': ['EEG', 'EM'],
    'EEG + HM': ['EEG', 'HM'],
    'EM + HM': ['EM', 'HM'],
    'EEG + EM + HM': ['EEG', 'EM', 'HM']
}

for sheet_name in TARGET_SHEETS:
    print(f"\n========================================================")
    print(f" 【完整功能版：超參數調校 + 晚期融合 + 單模態特徵重要性】任務層級: [{sheet_name}] ")
    print(f"========================================================")
    
    if sheet_name not in eeg_sheets or sheet_name not in em_sheets or sheet_name not in hm_sheets:
        continue

    eeg_raw = eeg_sheets[sheet_name].reset_index(drop=True)
    em_raw  = em_sheets[sheet_name].reset_index(drop=True)
    hm_raw  = hm_sheets[sheet_name].reset_index(drop=True)

    results_table_data = []
    importance_table_data = []  # 用於完整收集單模態的特徵重要性分數

    for class_a, class_b in pairwise_comparisons:
        comparison_name = f"{class_a} vs {class_b}"
        print(f"\n--- 正在進行二元對比與運算: [{comparison_name}] ---")

        eeg_sub = eeg_raw[eeg_raw['Reward'].isin([class_a, class_b])].reset_index(drop=True)
        em_sub  = em_raw[em_raw['Reward'].isin([class_a, class_b])].reset_index(drop=True)
        hm_sub  = hm_raw[hm_raw['Reward'].isin([class_a, class_b])].reset_index(drop=True)

        min_len = min(len(eeg_sub), len(em_sub), len(hm_sub))
        if min_len < 10:
            continue

        eeg_sub = eeg_sub.iloc[:min_len]
        em_sub  = em_sub.iloc[:min_len]
        hm_sub  = hm_sub.iloc[:min_len]

        def extract_features(df):
            drop_cols = [col for col in EXCLUDE_COLS if col in df.columns]
            X = df.drop(columns=drop_cols).select_dtypes(include=[np.number])
            return X

        X_dict = {
            'EEG': extract_features(eeg_sub),
            'EM':  extract_features(em_sub),
            'HM':  extract_features(hm_sub)
        }

        le = LabelEncoder()
        y = le.fit_transform(eeg_sub['Reward'])

        rf_pipeline = make_pipeline(StandardScaler(), RandomForestClassifier(random_state=42))
        xgb_pipeline = make_pipeline(StandardScaler(), XGBClassifier(random_state=42, eval_metric='logloss'))

        models_setup = {
            "Random Forest": (rf_pipeline, RF_PARAM_GRID),
            "XGBoost": (xgb_pipeline, XGB_PARAM_GRID)
        }

        for model_name, (pipeline, param_grid) in models_setup.items():
            prob_predictions = {combo: np.zeros((min_len, 2)) for combo in MODALITY_COMBINATIONS.keys()}

            # 1. 5-Fold 交叉驗證 & 晚期融合機率計算
            for train_idx, test_idx in cv.split(X_dict['EEG'], y):
                y_train, y_test = y[train_idx], y[test_idx]

                fold_probs = {}
                for m_key in ['EEG', 'EM', 'HM']:
                    X_tr = X_dict[m_key].iloc[train_idx]
                    X_te = X_dict[m_key].iloc[test_idx]

                    grid = GridSearchCV(estimator=pipeline, param_grid=param_grid, cv=3, scoring='accuracy', n_jobs=-1)
                    grid.fit(X_tr, y_train)

                    best_clf = grid.best_estimator_
                    fold_probs[m_key] = best_clf.predict_proba(X_te)

                for combo_name, m_list in MODALITY_COMBINATIONS.items():
                    combo_prob = np.mean([fold_probs[m] for m in m_list], axis=0)
                    prob_predictions[combo_name][test_idx] = combo_prob

            # 2. 收集單模態與融合決策的效能指標 (Performance Summary)
            for combo_name, probs in prob_predictions.items():
                y_pred_combo = np.argmax(probs, axis=1)
                acc = accuracy_score(y, y_pred_combo)
                precision, recall, f1, _ = precision_recall_fscore_support(y, y_pred_combo, average='weighted', zero_division=0)

                results_table_data.append({
                    'Modality_Fusion': combo_name,
                    'Comparison': comparison_name,
                    'Model': model_name,
                    'Accuracy': round(acc, 4),
                    'Precision': round(precision, 4),
                    'Recall': round(recall, 4),
                    'F1-Score': round(f1, 4)
                })

            # 3. 收集單模態 (EEG, EM, HM) 的特徵重要性分數 (Feature Importances)
            for m_key in ['EEG', 'EM', 'HM']:
                X_m = X_dict[m_key]
                feat_names = X_m.columns.tolist()
                
                final_grid = GridSearchCV(estimator=pipeline, param_grid=param_grid, cv=3, scoring='accuracy', n_jobs=-1)
                final_grid.fit(X_m, y)
                best_estimator = final_grid.best_estimator_

                if model_name == "Random Forest":
                    importances = best_estimator.named_steps['randomforestclassifier'].feature_importances_
                else:
                    importances = best_estimator.named_steps['xgbclassifier'].feature_importances_

                for f_name, imp_val in zip(feat_names, importances):
                    importance_table_data.append({
                        'Modality': m_key,
                        'Comparison': comparison_name,
                        'Model': model_name,
                        'Feature': f_name,
                        'Importance_Score': round(float(imp_val), 6)
                    })

    if len(results_table_data) > 0:
        results_df = pd.DataFrame(results_table_data)
        importance_df = pd.DataFrame(importance_table_data)
        
        safe_sheet_name = sheet_name.replace(" ", "_")
        excel_output_name = f"Complete_Late_Fusion_Results_{safe_sheet_name}.xlsx"
        full_excel_path = os.path.join(OUTPUT_DIR, excel_output_name)
        
        # 寫入包含「效能總表」與「特徵重要性」雙工作表的 Excel 檔案
        with pd.ExcelWriter(full_excel_path, engine='openpyxl') as writer:
            results_df.to_excel(writer, sheet_name='Performance_Summary', index=False)
            importance_df.to_excel(writer, sheet_name='All_Feature_Importances', index=False)

        print(f"\n========================================================")
        print(f" 【儲存成功】效能表與特徵重要性已儲存至: {full_excel_path}")
        print(f"========================================================")
