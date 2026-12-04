# 120秒ThAr追跡と環境の図

`data/all_roi_measurements_with_selection.csv` は1376フレーム×6 ROIで、1318フレームが共通選択を満たします。3枚の非120秒露出は再追跡前に除外されています。`python3 make_environment_figures.py` は同じ入力から全期間図、代表期間、ROI別相関を再作成します。室温区間は公称設定であり室内温度の連続測定ではありません。逐次追跡、共通の基準と時系列の相関に注意してください。
