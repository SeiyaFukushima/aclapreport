# aclapreport

![test](https://github.com/SeiyaFukushima/aclapreport/actions/workflows/test.yml/badge.svg)

## 機能

Assetto Corsa用のアプリ Telemetrick で書き出したCSVファイルを入力すると、各ラップタイム、最高速度、最低速度、スロットル開度、ブレーキ割合、使用燃料、タイヤ温度、セクターごとのタイムとベストセクターとの差を出力します。
また、ブレーキのしきい値を変更することができます。
エラーは標準エラー出力に出力されます。

## インストール

下記のコマンドをターミナルで入力してください。

```
$ git clone https://github.com/SeiyaFukushima/aclapreport.git
$ cd aclapreport
```

## 使用方法

基本の実行コマンドは次のとおりです。
`data.csv` の部分には、ご自身のCSVファイルの名前を入力してください。
`また、数字だけの出力にしたいときは、下記の |`--tsv` |で出力させることができます。
```
$ ./aclapreport < data.csv
```

こちらはサンプルデータでの出力例です。

```
$ ./aclapreport < data.csv
lap                      1         2         3         4
lap_time           103.805   102.600   102.498   101.775
speed_max            276.8     276.7     277.0     277.1
speed_min             73.6      75.5      75.5      76.2
throttle_avg          72.1      73.6      73.6      75.2
brake_pct             11.7      10.5      10.3       9.8
fuel_used            2.602     2.602     2.606     2.635
tyre_core             72.5      76.3      77.0      79.7
tyre_middle           71.7      72.1      72.8      76.0
tyre_outer            67.0      67.2      67.8      70.8
sector1             36.644    35.876    36.115    35.594
sector2             42.989    42.633    42.402    42.291
sector3             24.172    24.091    23.981    23.890
sector1_delta        1.050     0.282     0.521     0.000
sector2_delta        0.698     0.342     0.111     0.000
sector3_delta        0.282     0.201     0.091     0.000
```

## 出力項目の説明

| 項目 | 意味 | 単位 |
|---|---|---|
| `lap` | 何周目か | |
| `lap_time` | 1周するのにかかった時間 | s |
| `speed_max` | 最高速度 | km/h |
| `speed_min` | 最低速度 | km/h |
| `throttle_avg` | スロットル開度の平均(どのくらいアクセルを踏んでいるか) | % |
| `brake_pct` | ブレーキを踏んでいた割合 | % |
| `fuel_used` | 使用した燃料量 | L |
| `tyre_core` | `Tire Temp Core` の4輪の平均温度 | ℃ |
| `tyre_middle` | `Tire Temp Middle` の4輪の平均温度 | ℃ |
| `tyre_outer` | `Tire Temp Outer` の4輪の平均温度 | ℃ |
| `sector1`, `sector2`, `sector3` | セクターごとのタイム | s |
| `sector1_delta`, `sector2_delta`, `sector3_delta` | ベストセクターとの差 | s |

ベストセクターは、出力される周の中で、そのセクターが最も速かったタイムです。


## サンプルデータ

動作確認に使ったCSVを、Releaseに置いています。次のコマンドで、ダウンロードして試せます。

```
$ curl -L -o suzuka_sample.csv https://github.com/SeiyaFukushima/aclapreport/releases/download/v1.0.0/suzuka_sample.csv
$ ./aclapreport < suzuka_sample.csv
```

- ゲーム: Assetto Corsa
- 車: `rss_formula_rss_supreme_25`
- コース: `rt_suzuka-suzukagp`(3セクター)
- 周回数: 6周(完全な周は、1周目から4周目)

## オプション

| オプション | 説明 |
|---|---|
| `--tsv` | 周ごとに1行の、タブ区切りの数字だけを出す |
| `--header` | `--tsv` のとき、先頭に項目名の行を足す(`--tsv` なしではエラー) |
| `--brake-threshold PERCENT` | ブレーキとみなす踏み込み量(デフォルトは5) |
| `-h`, `--help` | 使い方を表示する |

## オプションの組み合わせ例

### 見たい項目だけを表示する

```
$ ./aclapreport < data.csv | grep '^lap_time'
lap_time           103.805   102.600   102.498   101.775
```

```
$ ./aclapreport < data.csv | grep '^tyre_core'
tyre_core             72.5      76.3      77.0      79.7
```

### ブレーキのしきい値を変える

しきい値を大きくすると、強く踏んだ時間だけが数えられます。

```
$ for t in 5 20; do echo "threshold $t:"; ./aclapreport --brake-threshold $t < data.csv | grep '^brake_pct'; done
threshold 5:
brake_pct             11.7      10.5      10.3       9.8
threshold 20:
brake_pct              8.3       8.1       8.2       7.9
```

### 数字だけの出力(`--tsv`)を加工する

`--tsv` は、周ごとに1行のタブ区切りです。列の番号は、出力項目の説明の表の順です。

最も速かった周を調べます。

```
$ ./aclapreport --tsv < data.csv | sort -t$'\t' -k2,2n | head -n 1 | cut -f1,2
4	101.775
```

セクター1の遅れが、小さい順に周を並べます。

```
$ ./aclapreport --tsv < data.csv | sort -t$'\t' -k14,14n | cut -f1,14
4	0.000
2	0.282
3	0.521
1	1.050
```

平均のラップタイムを求めます。

```
$ ./aclapreport --tsv < data.csv | awk -F'\t' '{s+=$2} END{printf "%.3f\n", s/NR}'
102.669
```

使用した燃料の合計(リットル)を求めます。

```
$ ./aclapreport --tsv < data.csv | awk -F'\t' '{s+=$7} END{printf "%.3f\n", s}'
10.445
```

ラップタイムが102.5秒より遅い周を探します。

```
$ ./aclapreport --tsv < data.csv | awk -F'\t' '$2 > 102.5 {print $1, $2}'
1 103.805
2 102.600
```

各周の、ベストセクターとの差の合計を求めます。ベストセクターをつなげた理想の周との、差になります。

```
$ ./aclapreport --tsv < data.csv | awk -F'\t' '{printf "%s %.3f\n", $1, $14+$15+$16}'
1 2.030
2 0.825
3 0.723
4 0.000
```

### ファイルに保存して、表計算ソフトで使う

項目名の行を付けて、タブ区切りのファイルに保存します。

```
$ ./aclapreport --tsv --header < data.csv > report.tsv
```

### 周の数が多いとき

縦の表は、周の数だけ横に広がります。`less -S` に渡すと、折り返さずに、矢印キーで横にスクロールして見られます。`q` キーで終了します。

```
$ ./aclapreport < data.csv | less -S
```


## 注意事項

- このコマンドは完全な周が対象です。それ以外のアウトラップや、終わりのラップのデータは出力しません。
- セクタータイムは、`Last Sector Time`(1秒に1回の記録)から取り出しています。セクターの合計が、ラップタイムと合わない周は、スキップされます(標準エラー出力に出ます)。
- 燃料の使用量は、約0.03リットルの誤差があります(燃料の記録が1秒に1回のため)。

## テスト

次のコマンドで、テストを実行できます。

```
$ python3 -m unittest
```

## 必要なソフトウェア

- Python
  - テスト済みバージョン: 3.10〜3.14

## テスト環境

- Ubuntu 24.04 LTS

## 使用したアプリ等
-https://overtake.gg/downloads/telemetrick.73265

-https://store.steampowered.com/app/244210/Assetto_Corsa/

## ライセンス

- このソフトウェアパッケージは、3条項BSDライセンスの下、再頒布および使用が許可されます。
- © 2026 Seiya Fukushima
