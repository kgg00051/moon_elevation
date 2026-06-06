# moon elevation

## 概要
かぐやが観測した月の高度データをプロットする。実装にはCodexを利用した。

## 実行方法

### 1. データダウンロード
[かぐや(SELENE)データアーカイブ](https://darts.isas.jaxa.jp/app/pdap/selene/index.html.ja)から以下をダウンロードし`./data`ディレクトリに配置

- データセットID `SLN-L-LALT-5-TOPO-GGT-NUM-V2.0`
- データセット名 `SELENE MOON LALT 5 TOPOGRAPHIC GRID DATA V2.0`

### 2. 実行
```
pip install -r requirements.txt

# 表示
python main.py

# pngのみ保存
python main.py --no-show --save moon_elevation.png
```

## その他
- [ホームページ](https://amulet.sakura.ne.jp/hnote/notebook/moon_elevation/)
