# Brain Load Monitor

脳の認知負荷を可視化し、守る

---

## 背景

長距離配送ドライバーの過労死から生まれた。
身体的過労死の時代から認知的過労死の時代へ。

「お父さんは、身体が悲鳴を上げているうちはまだ助かる。
でも脳が限界を迎えると、気づかないうちに倒れる。」

このシステムが、その「気づくタイミング」を可視化する。

---

## 概要

Zone 1-5で認知負荷を管理するシステム。
ハードウェア不要。ログと時刻データだけで動く。

| Zone | 名前 | 状態 | アクション |
|------|------|------|------------|
| Zone 1 | 🎯 最佳 | 完美 | 通常通り稼働 |
| Zone 2 | 😊 良好 | 安全 | 通常通り稼働 |
| Zone 3 | ⚠️ 注意 | 警告 | 応答0.5秒遅延 |
| Zone 4 | 🔥 警告 | 危険 | 応答1.5秒遅延 + Discord通知 |
| Zone 5 | 🛑 緊急 | 緊急 | 新規タスク15分停止 + 緊急アラート |

---

## インストール

```bash
# クローン
git clone https://github.com/juncyoco-coder/karasu-brain-load-monitor.git
cd karasu-brain-load-monitor

# 実行
python3 cognitive_load_monitor.py
```

---

## 使い方

### 手動実行

```bash
python3 cognitive_load_monitor.py --mode monitor
```

### Cron設定（每日8時レポート）

```bash
0 8 * * * /path/to/cognitive_load_monitor.py --mode cron >> /var/log/brain_load.log 2>&1
```

### Discord Webhook設定

`cognitive_load_monitor.py`の以下の行を編集：

```python
DISCORD_WEBHOOK_URL = "あなたのWebHook URL"
```

---

## ゾーン定義

### スコア算出

```
スコア = HRV(35%) + 作業時間(30%) + API(15%) + 深夜(10%) + EEG(10%)
```

| 閾値 | ゾーン |
|------|--------|
| <= 20 | Zone 1 |
| 21-40 | Zone 2 |
| 41-60 | Zone 3 |
| 61-80 | Zone 4 |
| > 80 | Zone 5 |

### 各要素

- **HRV**: 心拍変動（低いほど負荷が高い）
- **作業時間**: 連続作業時間（長いほど負荷が高い）
- **API**: API呼び出し回数
- **深夜**: 22時以降の作業フラグ
- **EEG**: 脳波推定値（オプション）

---

## 技術仕様

### 必要環境

- Python 3.8+
- Discord WebHook（通知用）
- crontab または similar（定期実行用）

### ファイル構造

```
karasu-brain-load-monitor/
├── README.md
├── LICENSE
├── cognitive_load_monitor.py
├── docs/
│   └── brain_load_monitor_doc.docx
└── logs/
    └── .gitkeep
```

### 出力ログ

- `logs/YYYY-MM-DD.json` - 日次データ
- `logs/cognitive_load_history.json` - 履歴

---

## ライセンス

MIT License - See LICENSE file

---

## 作者

Karasu-kun (カラス君)
Created: 2026-02-23
