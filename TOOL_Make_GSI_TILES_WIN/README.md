# GSI Tile Extractor by Index Grid (`extract_gsi_tiles_by_grid.py`)

インデックスグリッド（Shapefile形式のポリゴン群）の各矩形範囲に合わせて、**国土地理院（GSI）の地理院タイル**をダウンロード・結合し、指定した平面直角座標系へ投影変換したうえで **GeoTIFF** として一括出力するPythonスクリプトです。

---

## 主な機能

* **ZIP圧縮されたShapefileの直接読み込み**: 解凍の手間なく `.zip` 内のインデックスグリッドを直接処理します。
* **タイルの自動取得・キャッシュ**: ポリゴンの範囲に必要なタイル座標を自動計算してダウンロードします。隣接ポリゴン間で重複するタイルはメモリにキャッシュし、不要な再ダウンロードを防止します。
* **座標変換・切り抜き（クリッピング）**: Webメルカトル（`EPSG:3857`）で配信されている地理院タイルを結合後、指定の座標系（デフォルトは **JGD2011 / 平面直角座標系Ⅱ系：`EPSG:6670`**）へ再投影し、各ポリゴンの矩形範囲で切り抜きます。
* **GeoTIFF出力（LZW圧縮）**: 属性フィールド `PageName` の値を用いたファイル名（例：`StdMap_A1.tif`）で、LZW圧縮済みの3バンド（RGB）GeoTIFFを出力します。

---

## 動作環境・必要ライブラリ

Python 3.8 以上および以下のライブラリが必要です。

```bash
pip install geopandas rasterio shapely requests pillow numpy
```

---

## 入力データの要件

* **ファイル形式**: Shapefile一式（`.shp`, `.shx`, `.dbf`, `.prj` など）を格納した `.zip` ファイル
* **ジオメトリ**: 矩形のポリゴンフィーチャ群
* **必須属性フィールド**: `PageName`（出力ファイル名に使用される文字列フィールド）
* **座標参照系（CRS）**: `.prj` が含まれていれば自動で認識し、`TARGET_EPSG` へ変換します（`.prj` が欠落している場合は `TARGET_EPSG` として扱います）。

---

## 設定方法

スクリプト冒頭の「設定項目」セクションを環境に合わせて編集してください。

```python
# ================= 設定項目 =================
ZIP_PATH = r"D:\ArcGIS_Project\2603_Fukuoka_Ashiya\07_IndexGrid\IndexGRID_SHP.zip"  # 入力ZIPファイルのパス
OUTPUT_DIR = r"D:\ICM_DATA\R08_Ashiya_Fukuoka\02_ICM_TMP_Folders\01_Working\03_RasterMap"  # 出力先フォルダ
OUTPUT_PREFIX = "StdMap_"  # 出力ファイル名のプレフィックス
ZOOM = 18  # ズームレベル
TARGET_EPSG = 6670  # JGD2011 / 平面直角座標系Ⅱ系
TILE_URL = "https://cyberjapandata.gsi.go.jp/xyz/std/{z}/{x}/{y}.png"
# ============================================
```

> **Windows環境でのパス指定に関する注意**  
> パス文字列に `\01` や `\02` のような「バックスラッシュ＋数字」が含まれる場合、Pythonの特殊文字として誤認識されるのを防ぐため、必ず先頭に `r` を付けた raw文字列（`r"D:\..."`）で指定してください。

### タイル種別の切り替え例

`TILE_URL`（および必要に応じて `OUTPUT_PREFIX`）を変更することで、標準地図以外の地理院タイルも抽出可能です。

| 地図の種類 | `TILE_URL` の設定値 |
| :--- | :--- |
| **標準地図** | `https://cyberjapandata.gsi.go.jp/xyz/std/{z}/{x}/{y}.png` |
| **淡色地図** | `https://cyberjapandata.gsi.go.jp/xyz/pale/{z}/{x}/{y}.png` |
| **全国最新写真（シームレス）** | `https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/{z}/{x}/{y}.jpg` |
| **色別標高図** | `https://cyberjapandata.gsi.go.jp/xyz/relief/{z}/{x}/{y}.png` |

---

## 実行方法

スクリプトを配置したディレクトリで以下を実行します。

```bash
python extract_gsi_tiles_by_grid.py
```

実行すると、`OUTPUT_DIR` 内に `{OUTPUT_PREFIX}{PageName}.tif` の形式でGeoTIFFファイルが順次生成されます。

---

## 出力仕様・技術メモ

* **地上解像度（ピクセルサイズ）**: ズームレベル18における日本付近（北緯33度前後）の解像度に合わせ、`0.5 m / pixel`（`pixel_size = 0.5`）に設定しています。
* **リサンプリング手法**: 投影変換時の画質維持のため、バイリニア補間（`Resampling.bilinear`）を使用しています。
* **欠損タイルの扱い**: 海域や対象外エリアなどでタイルが存在しない（HTTPステータスが200以外）場合は、白色（RGB: `255, 255, 255`）で補完されます。

---

## 利用上の注意（出典の記載）

本スクリプトで取得する地図データは**国土地理院**が配信する「地理院タイル」を使用しています。  
サーバーへの過度な負荷を避けるため、スクリプト内ではリクエスト間にウェイト（`0.05秒`）とキャッシュ機構を設けています。また、作成したGeoTIFFや地図画像を公開・利用する際は、[国土地理院コンテンツ利用規約](https://www.gsi.go.jp/kikakuchousei/kikakuchousei40182.html) に従い、適切な出典の記載を行ってください。