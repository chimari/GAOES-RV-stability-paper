# 気圧補正後の長期 dy と外気温（湿度50%）

`roi3_pressure_corrected_lagged_temperature_humidity50.pdf/png` が論文用の図です。上段は ROI 3 の日付ディレクトリごとの中央値 dy から気圧の理論予測成分だけを引いた値（青）と、外気温の30日平均を窓末からさらに30日遅らせたもの（橙・右軸は逆向き）。30日平均は、観測日の外気温の平均であり、連続モニターの時間平均ではない。少なくとも7観測日が必要。時間窓中心の名目上の経過は44.5日だが、観測間隔は不均一で実効的な中心時刻は異なる。背景の色は室温設定期間の暫定区分で、正確な設定変更時刻を示すものではない。

下段は20℃設定の2025年と2026年（7月まで）を分けた散布図と各年別の線形フィット。各候補の平均窓・遅れを共通の観測日で比較するため、全候補が有効な日を使用した記述的な相関であり、r と N は2025年 -0.934・131日、2026年 -0.859・117日。30日・30日という選択は同じデータの探索を含み、独立検証ではない。外気温と長期変化の関連は季節性と共変し、物理的な時間遅れや原因はこの図だけでは確定しない。2025年に求めた関係をそのまま2026年に適用すると、平均残差 -0.219 pixel、RMS 0.244 pixelである。これは外気温だけの関係を精密な予測に使うことの限界を示す。

気圧成分は基準フレーム GRA00002746（2023-08-01、OUT-P開始終了平均974.55 hPa）と各フレームの気圧差から、Filippenkoの屈折率式、室温一定20℃、RH一定50%を仮定して求め、局所分散を使って元画像のdyに換算した。室温を全期間で20℃固定にしているのは、あくまで「気圧だけ」の予測を引くためであり、実際に全期間が20℃だったとの意味ではない。RHも室内での実測ではない。区間ごとのゼロ点合わせ、dxによる補正、外気温補正は実施していない。ROI3に相当するaperture 12–14から7本の校正線を選び、2023-08-02の波長解の局所分散を用いる近似。全線・スライスを画像と直接照合したわけではない。基準FITSは2023-08-01、局所分散は2023-08-02なので混同しないこと。

以前の解析で、湿度を0%から50%へ変更した効果は旧選別の1321フレームで最大 5.37e-7 pixel。rの変化も最大8e-8未満で、結果は実質的に変わらない。これは基準・対象で同一の湿度と温度を仮定した場合の結果である。逐次重心追跡による累積dyには、後に不良として除外されたフレームが過去の追跡履歴に含まれ得る。

再現は `python3 run_all.py`。numpy、pandas、matplotlibが必要。元画像は含まず、採否付きROI測定値CSVと基準のIRAF波長・aperture DBを含む。`frame_pressure_theory_and_residual.csv`、`daily_temperature_windows.csv`、`common_date_samples.csv`、`example_linear_fits.csv` に中間値・集計を収録。

Suggested caption: Long-term residual dispersion-direction shift of ROI 3 after subtracting the pressure prediction, and its relationship with outdoor temperature. (a) Daily-directory medians of the residual shift and a 30-day mean of outdoor temperature with the averaging window ending 30 days earlier. The temperature axis is inverted. The pressure prediction assumes constant room temperature of 20 °C and relative humidity of 50%; shaded regions mark approximate 19 °C and 21 °C room setpoints. (b) Relationships for 2025 and the partial year 2026, when the room setpoint was 20 °C. Lines are independent descriptive fits for each year. The smoothing and delay were selected after exploratory analysis, and the correlations do not establish causality.
