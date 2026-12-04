from pathlib import Path

tgt_parent_dir = Path(r"D:\ICM_DATA\R08_Ashiya_Fukuoka")

# 作成するサブフォルダの相対パス一覧
folders = [
    "01_ICM_MasterDataBase",
    "02_ICM_TMP_Folders",
    "03_BoundaryConditions",
    "04_OtherFiles",
    "05_ICMT",
    "06_SHP",
    "07_BaseMap2500",
    "08_Rainfall_CSV",
    "09_Movie",
    "10_MapOutPNG",
    "11_SelectionList",
    "12_MapOutMovie",
    "02_ICM_TMP_Folders/01_Working",
    "02_ICM_TMP_Folders/02_Results",
    "02_ICM_TMP_Folders/01_Working",
    "02_ICM_TMP_Folders/01_Working/01_BackGroundSHP",
    "02_ICM_TMP_Folders/01_Working/02_AerialPhoto",
    "02_ICM_TMP_Folders/01_Working/03_RasterMap",
]

for folder in folders:
    target_path = tgt_parent_dir / folder
    # parents=True: 途中の親ディレクトリが存在しない場合も自動作成
    # exist_ok=True: すでにフォルダが存在していてもエラーにせずスキップ
    target_path.mkdir(parents=True, exist_ok=True)
    print(f"Created: {target_path}")

print("すべてのフォルダ作成が完了しました。")