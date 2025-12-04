# InfiniBand Traffic Monitor

InfiniBandトラフィックモニタリングツールのTUI版です。リアルタイムでInfiniBandネットワークのトラフィック情報を表示し、ネットワークのパフォーマンスを監視できます。

## 概要

このツールは、InfiniBandネットワークのトラフィックをリアルタイムで監視するためのTUI（テキストユーザーインターフェース）アプリケーションです。ncursesライブラリを使用して、コンソール上でリアルタイムのトラフィック情報を表示します。

## 特徴

- リアルタイムのInfiniBandトラフィック監視
- TUIインターフェースによる直感的な表示
- TX/RXバイト数とGB/sの表示
- キーボード操作による終了
- 自動更新機能（デフォルト1秒間隔）

## システム要件

- Python 3.x
- InfiniBandドライバとツール
- `ibstat`コマンド
- `perfquery`コマンド
- `ibv_devinfo`コマンド（推奨）

## インストール

このツールはPythonスクリプトとして実行されるため、特別なインストールは必要ありません。

```bash
# Python環境を確認
python --version

# 必要なInfiniBandツールがインストールされているか確認
which ibstat perfquery ibv_devinfo
```

## 使用方法

### 基本的な実行

```bash
python ibmon.py
```

### 更新間隔の指定

```bash
# 5秒ごとに更新
python ibmon.py 5
```

### 終了方法

- 'q'キーを押すとアプリケーションを終了します

## 表示内容

| 列名 | 説明 |
|------|------|
| LID | ポートのLogical Identifier |
| Port | InfiniBandポート番号 |
| TX Bytes | 送信バイト数 |
| RX Bytes | 受信バイト数 |
| TX GB/s | 送信速度 (GB/s) |
| RX GB/s | 受信速度 (GB/s) |

## データの説明

- **TX/RX Bytes**: InfiniBandポートの送受信バイト数
- **TX/RX GB/s**: InfiniBandポートの送受信速度（GB/s）
- **LID**: Logical Identifier（ポートの論理識別子）
- **Port**: InfiniBandポート番号

## 注意事項

- このツールはInfiniBandのトラフィック情報を表示するものであり、精度は保証されません
- プログラムを実行するには、適切な権限とInfiniBandの設定が必要です
- `perfquery`および`ibv_devinfo`コマンドがシステムにインストールされている必要があります
- ネットワークの負荷を軽減するために、更新間隔は最小1秒に設定されています

