# 湿度50%を仮定したThAr気圧応答とFilippenkoの式

本図はdry-air版の後継。分光器室内の相対湿度を50%と仮定し、同夜内の基準および比較の両ThArで室温と湿度は変化しないものとする。50%は実測値ではなく仮定。室温は当該運用期間の設定値19℃、20℃、21℃。室内の湿度・温度変化によるシフトを測定した結果ではない。アウトドアのOUT-Hは室内湿度として使わない。

Filippenko (1982), PASP 94, 715, doi:10.1086/131052, equations (1)–(3) を使用。波長λは真空μm、Tは℃、pとf（水蒸気分圧）はmmHg：

```
(n_15,760 − 1) × 10^6 = 64.328 + 29498.1/(146 − λ^−2) + 255.4/(41 − λ^−2)
n_dry(P,T) − 1 = (n_15,760 − 1) p[1 + (1.049 − 0.0157 T)×10^−6 p] / [720.883(1 + 0.003661 T)]
n_humid = n_dry − 10^−6 [(0.0624 − 0.000680/λ²)/(1 + 0.003661 T)] f
Δv_theory = c [n(P_reference,T,RH)/n(P_target,T,RH) − 1]
```

水蒸気分圧f = RH × 飽和水蒸気圧（hPa）×760/1013.25。飽和水蒸気圧は updated Buck expression (1996), e_s=6.1121 exp[(18.678−T/234.5) T/(257.14+T)] hPa。たとえば20℃・RH50%なら e_s=23.38 hPa、f=8.77 mmHg。IRAFの空気中波長を標準空気屈折率で真空波長に近似変換し入力する。各ThAr露出のOUT-PSTR/PEND算術平均を圧力として使用。理論波長ずれの式は固定した装置の気圧依存を近似したモデルであり、Filippenko論文の直接の分光器モデルではない。

水蒸気項を入れるとnの絶対値は変化するが、同じ室温・湿度とするThAr対ではその大部分が共通に打ち消される。過去331日・606対のすべての線で再計算したところ、RH0%→50%の理論気圧係数の変化は各apertureで約−0.0000396〜−0.0000397 m/s/hPa。15 apertureの観測係数約−88.0〜−90.6、RH50%理論約−80.6〜−81.0 m/s/hPaの差は実質的に変わらない。実データの全線から計算した補正後フレーム別中央値のRMSはdry 46.255475、RH50% 46.255451 m/s。ラウンドするといずれも46 m/s。最大フレーム差0.000354 m/s。これらは湿度が基準と対象とで同じ仮定であり、異なる場合への一般結論ではない。

## 図とデータ

`thar_pressure_coefficient_humidity50_vs_wavelength.pdf/png`: 上段は実測（青）とRH50%予測（橙破線）、下段は実測−理論。606 frame pairs / 331日付・15 IRAF aperture。空気中波長は各apertureで各フレーム対の線中央値をさらにフレーム対で中央値とした代表値。各データ点の実測は、対応輝線の速度差の中央値のΔPに対する原点固定線形回帰、係数はΣΔP Δv/ΣΔP²。理論値も各線を個別にRH50%で予測した後、同様に集約。エラーバーは日付単位5000回bootstrapの95%区間。全apertureで同じリサンプルを使うため次数間の相関を保持。系統誤差や日をまたいだ時間相関は含まず、各apertureが独立という意味ではない。RH0の結果はRH50と重なるため別線は表示していない。

`pressure_coefficient_by_wavelength.csv` に乾燥・RH50%・両差、観測値、観測−RH50%、bootstrap区間、公称エシェル次数・IRAF DB次数を記録。`frame_humidity50_results.csv` は各フレーム対の理論値・補正後残差の中央値。`aperture_frame_humidity50_theory.csv` は各次数・対の線中央値。`bootstrap_coefficients.npz` は共通リサンプリングの推定値。

Suggested caption: "Pressure coefficients of same-night ThAr velocity shifts as a function of wavelength. The dashed line connects predictions based on the refractive-index formulae in Filippenko (1982), assuming a constant relative humidity of 50% and the nominal spectrograph-room temperature setting for each observing date. Each point represents the frame-pair-weighted zero-intercept slope for one aperture. Error bars show 95% observing-date bootstrap intervals; instrumental and environmental systematic uncertainties are not included. The same 606 frame pairs from 331 dates enter all apertures, so the coefficients are correlated. The dry-air prediction is indistinguishable at the plotted scale."

## 公称次数と既存IRAF較正DBの番号

図の物理エシェル次数は公開解析手順表の101–115を使用する。別途、この1D解析で生成された `ecpilot_ref.center` のfeature行の第二列を439日分点検すると、aperture 1–15に対して103–117（すべて公称次数+2）が記録されていた。較正DBの係数部の次数範囲にも103–117と記されている。これは表示に用いた公称次数とは別のラベルとして `iraf_ec_database_order` に保持した。番号のずれが波長解の記述にどのように関わるかは未解明で、単なる表示だけの問題と決めつけない。既存DBを変更したり、1D再処理を行ったりはしていない。図の測定・理論係数は波長とapertureに紐付けた従来の結果をそのまま使用。`order_label_audit_summary.csv` と `order_label_audit_by_date.csv` に確認結果を収録。`python3 audit_echelle_order.py /path/to/nights` で元の較正DBから再検証できる。

## 再現

`python3 make_figure.py` は同梱の集約CSVから図と結果表を再生成（numpy, pandas, matplotlib）。湿度予測を元の各輝線から再集約するには、全期間の `summary_1d_mean_qc_20260731.tar.gz` の `nights` ディレクトリを展開し、`python3 recompute_humidity_medians.py /path/to/nights` を先に実行。空気中波長、基準・比較の実気圧およびTを使った既存のdry予測を各線ごとに再現し、最大誤差は6.7×10⁻⁸ m/s。元FITSと全線テーブルは同梱していない。
