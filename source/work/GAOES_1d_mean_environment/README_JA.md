# GAOES-RV ThAr 一次元処理：開始・終了平均と2D選別の反映版

期間は 2023-08-01〜2026-07-31 の日付ディレクトリ。元の FITS は変更しません。2D測定の全フレーム選別結果（1321枚 accepted、58枚 reject_any_roi）を固定した `frames_2d_qc.csv` を収録しています。ROIの一つ以上で除外されたフレームは基準・対象の双方から除外します。2D結果に存在しないCOMPARISONは、不良と断定せず未照合として除外・記録します。

日ごとに有効な最初のThArを基準とし、その前後2時間以内の20枚の連続Flatからアパーチャーを作成します。後から撮ったFlatも使えますが、Flat群の末尾が2枚目の有効ThAr以降となる場合などは自動処理せず blocked とします。20枚ない日、OUT-PSTR または OUT-PEND の欠測なども blocked として記録します。対象が1枚のみの日は1D化されますが、その日の比較ペアはありません。分光器室の温度区分は従来の期間設定を用い、境界付近はフラグをつけます。日付と温度区分は後の科学解析時に再確認してください。

## 実行例（kuromi）

仮想環境で astropy、numpy、pandas、scipy、matplotlib が使え、`/usr/bin/python3` からPyRAFが使えることが前提です。従来と同じ `/home/taji/IRAF/GAOES-RV_ql` および `/home/taji/IRAF/hds_iraf` を参照します。

```bash
cd ~/work/GAOES-stability/GAOES_1d_mean_environment
python3 -u inventory.py \
  --data-root ~/storage/GAOES-RV \
  --output ~/work/GAOES-stability/inventory_1d_mean_qc_20260731 \
  --end 2026-07-31 \
  --qc-2d frames_2d_qc.csv
```

既存のインベントリには上書きしません。`inventory.csv`、`plans/*.json`、`qc_2d_audit.csv` に結果と判断理由を記録します。初めに2日を試します。

```bash
python3 -u run.py \
  --inventory ~/work/GAOES-stability/inventory_1d_mean_qc_20260731 \
  --output ~/work/GAOES-stability/results_1d_mean_qc_20260731 \
  --max-nights 2
```

2日分が completed となりQAに明らかなエラーがないことを確認後、同じコマンドから `--max-nights 2` を外して残りを続行します。途中で失敗した日は記録され、通常の再開では自動再試行しません。3日連続失敗すると停止します。失敗日を確認後に再試行するには `--retry-failed` を使います。

```bash
python3 -u run.py \
  --inventory ~/work/GAOES-stability/inventory_1d_mean_qc_20260731 \
  --output ~/work/GAOES-stability/results_1d_mean_qc_20260731
```

出力は従来の結果と別にします。各日ごとに日次Flatの作成、基準ThArの波長同定、後続ThArの一次元抽出・同一基準による較正、輝線位置と複数線の幅の測定を行います。通常の中間Flatなどは削除し、検証済みのアーカイブには抽出済みスペクトル、線測定、アパーチャー検証などを保持します。処理の失敗時は解析用作業領域が残る場合があります。

結果のレビュー用に小さな集約ファイルを作ります（処理途中でも可）。新しい名前を指定してください。

```bash
python3 collect_summary.py \
  --inventory ~/work/GAOES-stability/inventory_1d_mean_qc_20260731 \
  --output ~/work/GAOES-stability/results_1d_mean_qc_20260731 \
  --archive ~/work/GAOES-stability/summary_1d_mean_qc_20260731.tar.gz
```

この集約ファイルには、計画、2D採否、進行状態、日別の輝線比較・QAと失敗ログを含みます。生画像や抽出スペクトル自体は含まれません。一次元測定では `status=ok` の閾値が20本と低いため、それだけを根拠に科学解析の品質を保証しません。基準画像・対象画像双方の輝線数、ライン幅やアパーチャー状態、波長解残差を追加点検します。気圧補正の係数は別の観測夜で評価し、日単位の独立性を保って予測性能を検証します。

## 開始・終了値の扱い

COMPARISONの OUT-PSTR、OUT-PEND、OUT-TSTR、OUT-TENDを記録し、平均気圧・平均ドーム気温を計算します。基準と対象のそれぞれについて平均気圧を取り、その差を理論補正・回帰に使います。平均値は二点の算術平均で、露出中の変動が非線形の場合の正確な時間平均ではありません。気圧のいずれかが欠ける日付は blocked とし片側だけの値で代用しません。気温の欠測は記録しますが気圧による処理をブロックしません。OUT-T はドーム側であり分光器室温の測定ではありません。理論計算の温度は、従来どおり期間ごとの分光器室の設定値です。

この改修前のインベントリ・結果ディレクトリは使わず、上記の新しい名前でインベントリから作成してください。最初の2夜を再実行してQAを比較することを推奨します。旧版の結果は消しません。合成データでインベントリ選択および平均気圧差を検証していますが、PyRAF実データでの改修版通し試験はkuromiで必要です。
