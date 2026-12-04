import io
import math
import os
import time
import geopandas as gpd
import numpy as np
from PIL import Image
import rasterio
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, reproject
import requests
from shapely.geometry import box

# ================= 設定項目 =================
ZIP_PATH = r"D:\ArcGIS_Project\2603_Fukuoka_Ashiya\07_IndexGrid\IndexGRID_SHP.zip"  # 入力ZIPファイルのパス
OUTPUT_DIR = r"D:\ICM_DATA\R08_Ashiya_Fukuoka\02_ICM_TMP_Folders\01_Working\03_RasterMap"  # 出力先フォルダ
OUTPUT_PREFIX = "StdMap_"  # 出力ファイル名のプレフィックス
ZOOM = 18  # ズームレベル
TARGET_EPSG = 6670  # JGD2011 / 平面直角座標系Ⅱ系
TILE_URL = "https://cyberjapandata.gsi.go.jp/xyz/std/{z}/{x}/{y}.png"
# 標準地図："https://cyberjapandata.gsi.go.jp/xyz/std/{z}/{x}/{y}.png"
# 航空写真："https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/{z}/{x}/{y}.jpg"
# ============================================

# 出力フォルダの作成
os.makedirs(OUTPUT_DIR, exist_ok=True)

# タイルキャッシュ用（同じタイルを何度もダウンロードしないため）
tile_cache = {}

# Webメルカトル（EPSG:3857）の全世界の最大範囲（メートル）
ORIGIN_SHIFT = 2 * math.pi * 6378137 / 2.0


def meters_to_tile(mx, my, zoom):
    """EPSG:3857の座標(m)からタイル座標(x, y)を計算"""
    res = (2 * ORIGIN_SHIFT) / (256 * (2**zoom))
    px = (mx + ORIGIN_SHIFT) / res
    py = (ORIGIN_SHIFT - my) / res
    tx = int(px // 256)
    ty = int(py // 256)
    return tx, ty


def tile_to_meters_bounds(tx, ty, zoom):
    """タイル座標(x, y)からEPSG:3857のバウンディングボックス(minx, miny, maxx, maxy)を計算"""
    res = (2 * ORIGIN_SHIFT) / (256 * (2**zoom))
    minx = tx * 256 * res - ORIGIN_SHIFT
    maxx = (tx + 1) * 256 * res - ORIGIN_SHIFT
    maxy = ORIGIN_SHIFT - ty * 256 * res
    miny = ORIGIN_SHIFT - (ty + 1) * 256 * res
    return minx, miny, maxx, maxy


def download_tile(z, x, y):
    """地理院タイルをダウンロード（キャッシュ機能付き）"""
    key = (z, x, y)
    if key in tile_cache:
        return tile_cache[key]

    url = TILE_URL.format(z=z, x=x, y=y)
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (compatible; GSI_Tile_Downloader/1.0)"
        )  # 礼儀としてUAを設定
    }
    try:
        res = requests.get(url, headers=headers, timeout=10)
        if res.status_code == 200:
            img = Image.open(io.BytesIO(res.content)).convert("RGB")
            arr = np.array(img)
            tile_cache[key] = arr
            time.sleep(0.05)  # サーバー負荷軽減のためのわずかなウェイト
            return arr
        else:
            # タイルが存在しない（海など）場合は白画像で埋める
            blank = np.full((256, 256, 3), 255, dtype=np.uint8)
            tile_cache[key] = blank
            return blank
    except Exception as e:
        print(f"タイル取得エラー ({z}/{x}/{y}): {e}")
        return np.full((256, 256, 3), 255, dtype=np.uint8)


def main():
    # ZIP内のShapefileを直接読み込み
    gdf = gpd.read_file(f"zip://{ZIP_PATH}")

    # 元のデータにCRSが設定されていない場合の保険としてEPSG:6670を割り当て
    if gdf.crs is None:
        gdf.set_crs(epsg=TARGET_EPSG, inplace=True)
    else:
        gdf = gdf.to_crs(epsg=TARGET_EPSG)

    # タイル範囲計算用にEPSG:3857へ変換したGeoDataFrameを作成
    gdf_3857 = gdf.to_crs(epsg=3857)

    total = len(gdf)
    print(f"全 {total} 件のポリゴン処理を開始します...")

    for idx, row in gdf.iterrows():
        page_name = str(row["PageName"]).strip()
        out_path = os.path.join(OUTPUT_DIR, f"{OUTPUT_PREFIX}{page_name}.tif")

        # 対象ポリゴンのバウンディングボックス（EPSG:6670）
        minx_6670, miny_6670, maxx_6670, maxy_6670 = row.geometry.bounds

        # 対象ポリゴンのバウンディングボックス（EPSG:3857）
        minx_3857, miny_3857, maxx_3857, maxy_3857 = gdf_3857.loc[
            idx
        ].geometry.bounds

        # 必要なタイルのX, Y範囲を取得
        tx_min, ty_max = meters_to_tile(minx_3857, miny_3857, ZOOM)
        tx_max, ty_min = meters_to_tile(maxx_3857, maxy_3857, ZOOM)

        # タイルを結合して1枚の大きなNumPy配列（モザイク）を作成
        cols = tx_max - tx_min + 1
        rows = ty_max - ty_min + 1
        mosaic = np.zeros((rows * 256, cols * 256, 3), dtype=np.uint8)

        for r_idx, ty in enumerate(range(ty_min, ty_max + 1)):
            for c_idx, tx in enumerate(range(tx_min, tx_max + 1)):
                tile_arr = download_tile(ZOOM, tx, ty)
                mosaic[
                    r_idx * 256 : (r_idx + 1) * 256,
                    c_idx * 256 : (c_idx + 1) * 256,
                    :,
                ] = tile_arr

        # モザイク画像全体の地理座標範囲（EPSG:3857）
        m_minx, _, _, m_maxy = tile_to_meters_bounds(tx_min, ty_min, ZOOM)
        _, m_miny, m_maxx, _ = tile_to_meters_bounds(tx_max, ty_max, ZOOM)
        src_transform = from_bounds(
            m_minx, m_miny, m_maxx, m_maxy, cols * 256, rows * 256
        )

        # 出力画像の解像度設定（ズーム18・日本付近の地上解像度 約0.5m/pixel に合わせる）
        pixel_size = 0.5
        dst_width = int(round((maxx_6670 - minx_6670) / pixel_size))
        dst_height = int(round((maxy_6670 - miny_6670) / pixel_size))
        dst_transform = from_bounds(
            minx_6670, miny_6670, maxx_6670, maxy_6670, dst_width, dst_height
        )

        # rasterio用に軸を (高さ, 幅, バンド) -> (バンド, 高さ, 幅) に変換
        src_data = np.transpose(mosaic, (2, 0, 1))
        dst_data = np.zeros((3, dst_height, dst_width), dtype=np.uint8)

        # EPSG:3857 から EPSG:6670 へ投影変換（ワープ）＆ポリゴン範囲で切り抜き
        for band in range(3):
            reproject(
                source=src_data[band],
                destination=dst_data[band],
                src_transform=src_transform,
                src_crs="EPSG:3857",
                dst_transform=dst_transform,
                dst_crs=f"EPSG:{TARGET_EPSG}",
                resampling=Resampling.bilinear,
            )

        # GeoTIFFとして書き出し（LZW圧縮）
        with rasterio.open(
            out_path,
            "w",
            driver="GTiff",
            height=dst_height,
            width=dst_width,
            count=3,
            dtype=dst_data.dtype,
            crs=f"EPSG:{TARGET_EPSG}",
            transform=dst_transform,
            compress="lzw",
        ) as dst:
            dst.write(dst_data)

        print(f"[{idx + 1}/{total}] 出力完了: {out_path}")

    print("すべての処理が完了しました。")


if __name__ == "__main__":
    main()