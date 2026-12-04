# 実行に使用した測定・解析プログラムの保存

2026年12月4日に kuromi から収集したファイルです。収集した `work/` および `IRAF/` を収録しています。未圧縮のソースは元の相対構成を保持しています。元のFITS画像・日別較正画像・IRAFの実行環境そのものは含みません。

- `work/GAOES_1d_mean_environment/`：1D処理の実行版。`*.py` をファイル名順に並べ、各ファイルの名前とバイト列を順に SHA-256 に入力したハッシュは `1d6ef2bacb0cf8bb823ff69142ba771bc4324e4f7331e874ea6880a02690a593` で、処理済み439日分の `pipeline_version.json` に記録されたコードハッシュと一致しました。入力データ・外部のIRAF環境まで一致することを意味するわけではありません。
- `work/gaoes_stability/src/`：ユーザーが2D再測定で指定したコード。`measure.py` の SHA-256 は `792a9858906ece772d041cf99ffbe0285d118f8e5a8087dc70de9c9294eee5fc`。実行当時のソースハッシュ記録がないため、過去の実行時のバイト列と独立に照合したものではありません。３枚を除外する実行ラッパー・ログ・集計は `../reproduction/2d_tracking.zip` にあります。
- `IRAF/hds_iraf/`：収集時の CL や Python 補助スクリプト。`gaoes_ecfw.cl` の SHA-256 は `2b52a552f9d20de6a8b9dbab37bb5d1514f8144afee10b2a68a6feb1c6d0442e` で、ユーザーの以前の報告と一致します。

収集時の元の `MANIFEST.json` の110ファイルすべての SHA-256 はアーカイブ内容と一致しました。ファイルは無修正です。`IRAF/hds_iraf/pyraf/gaoes_overscan.py` は10行目の構文が不完全で Python 3 では実行できません。これは補助スクリプトであり、実行版 `worker.py` は `iraf.gaoes_overscan` タスクを呼び出しています。この状態を保存し、過去の解析が当該 Python ファイルを使ったと推定しません。

図の再現セットは `../reproduction/`、気圧補正スクリプトは `../software/` を参照してください。実行当時のファイルを保存しているため、同梱の各旧READMEには過去の選別数が残る場合があります。論文の最終選別は図再現データの説明を参照してください。
