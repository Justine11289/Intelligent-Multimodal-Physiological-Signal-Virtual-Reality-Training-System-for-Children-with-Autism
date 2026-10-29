訊號：ERP、EM、HM、PSD
情境：All(看圖片的整段)、Ans(正確答案圖片)、NonAns(非正確答案的另外三個圖片)
組別：TD(正常)、Pre(前測)、Post(後測)

# 單一模態
Code：ERP.ipynb、EM.ipynb、HM.ipynb、PSD.ipynb (Single.ipynb只是把前面四個放在同一個程式碼裡面方便跑)
Data：PSD_Image(TDvsPre -> Combined、Post)、Single.xlsx、Post.xlsx
注意：不管單一受試者的其他訊號有沒有缺失，只顧自己指定的訊號，

# 多模態
Code：ERP.ipynb、EM.ipynb、HM.ipynb、PSD.ipynb (Single.ipynb只是把前面四個放在同一個程式碼裡面方便跑)
Data：PSD_Image(TDvsPre -> Combined、Post)、Fusion.xlsx、Post_Fusion.xlsx
注意：只挑有共同訊號的受試者去做LOOCV的test，其他資料仍然拿去訓練

Models.xlsx紀錄所有模型的嘗試數據