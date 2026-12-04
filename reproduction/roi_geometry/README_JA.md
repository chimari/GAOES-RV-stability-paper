# GAOES-RV のROI配置とThAr画像

`roi_layout_and_thar_image.pdf` / `.png` は、2D重心解析に使用したROIと、同一の生画像座標で示した実際のThArフレームのROI4切り出し。画像は2025-01-10の120秒露出、GRA00016491.fitsの生画像 x=700–999, y=1800–2099（NumPy 0起点、上下左右の両端を含む）。提供済み `data/ROI4_GRA00016491_cutout.npz` は元画像からの300×300ピクセルのカットアウトで、元FITSヘッダの主要情報を `data/ROI4_cutout_metadata.json` に保存している。全6 ROIのログで同一フレームがuse_global=Trueと記録されている。分析画像にoverscan補正はかけていない。

左は測定コードのROI定義そのものと、後の重ね合わせ解析に使う3本の輝線の中心スライスの推定位置を表示。点は図(b)と同じ基準フレーム GRA00016491 について、当夜のIRAFアパーチャートレースと波長較正線の座標を生画像座標へ戻して求めた。5スライスを単一の位置で代表したもので、元画像の各ピークを直接照合したものではない。300×300 pix、0起点の座標で、xは右向き・yは下向きに増加。xはクロス分散側、yは分散方向であり、波長が増える向きを示すものではない。灰色の領域は公開gaoes_overscan.clがコピーする生画像の列領域x=50–1073, 1174–2197と行y=1–4102の模式で、全CCD実効範囲を直接検証したものではない。ROI枠の色は区別のためでROI4を太く示す。

右は実際のROI4のデータをasinhストレッチで表示。5–99.8パーセンタイルの490–1803.004を表示範囲とし線形幅60。表示上の明るい部分はクリップしているが、画像表示の白飛びから検出器の飽和を判断しない。値の単位はヘッダから確認できないためpixel valueとして表示した。重心測定には元の値を使い、このストレッチは可視化にのみ使用。

Suggested caption:
"Measurement regions and a representative ThAr frame. (a) Six 300 × 300 pixel regions of interest (ROIs) used to track the two-dimensional spectral format in raw detector coordinates. The highlighted ROI 4 is shown in panel (b). The symbols mark approximate central-slice positions of the three ThAr lines used in the profile comparison (see Section [X]); these are derived from the aperture traces and wavelength calibration of the same frame. Gray areas indicate the image sections retained by the overscan-processing script. (b) ROI 4 from the 120 s comparison exposure GRA00016491 obtained on 2025 January 10. The image is displayed with an asinh stretch; its brightest values are clipped for display. Coordinates are zero based, with x increasing to the right and y increasing downward."

## 再現

`python3 make_figure.py`。numpyとmatplotlibが必要。同梱のfloat32・300×300切り出し配列と由来を検証する。フルサイズFITSは含まない。`data/selected_lines_20250110.csv` に3線のIRAF座標と生画像座標を記録。Section [X] は原稿の構成確定後に相互参照へ置き換える。出力PDFは図中文字を保持、画像部分はラスタ。

