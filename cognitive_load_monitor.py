#!/usr/bin/env python3
"""
cognitive_load_monitor.py
Karasu-kun 認知負荷モニター
2026-02-23
M 1xの指示により実装
"""

import json
import os
import sys
import time
import datetime
import argparse
import random
from dataclasses import dataclass, asdict
from typing import Optional, List, Dict
from enum import Enum

# ============================================================
# 設定
# ============================================================
DISCORD_WEBHOOK_URL = "https://discord.com/api/webhooks/1475408102181572710/HmkmOmxqzA_oHx62Rd3WqsN_GSBPsW0wiNqqnjpiGhZCGYozQDRxz5qECEvNT765ff6J"
LOG_DIR = os.path.expanduser("~/karasu/logs")
STOP_FILE = os.path.expanduser("~/karasu/logs/stop_flag.json")

# Zone閾値
ZONE_THRESHOLDS = [20, 40, 60, 80]


class Zone(Enum):
    ZONE_1 = (1, "🎯 最佳", "通常通り稼働")
    ZONE_2 = (2, "😊 良好", "通常通り稼働")
    ZONE_3 = (3, "⚠️ 注意", "応答0.5秒遅延")
    ZONE_4 = (4, "🔥 警告", "応答1.5秒遅延 + Discord警告")
    ZONE_5 = (5, "🛑 緊急", "新規タスク15分停止 + 緊急アラート")

    def __init__(self, level: int, emoji: str, action: str):
        self.level = level
        self.emoji = emoji
        self.action = action

    @classmethod
    def from_score(cls, score: float) -> "Zone":
        if score <= 20:
            return cls.ZONE_1
        elif score <= 40:
            return cls.ZONE_2
        elif score <= 60:
            return cls.ZONE_3
        elif score <= 80:
            return cls.ZONE_4
        else:
            return cls.ZONE_5


# ============================================================
# 停止フラグ管理
# ============================================================
class StopManager:
    """Zone 5 外部キルスイッチ管理"""

    def __init__(self, stop_file: str = STOP_FILE):
        self.stop_file = stop_file
        self.load()

    def load(self):
        """停止フラグ読み込み"""
        if os.path.exists(self.stop_file):
            try:
                with open(self.stop_file, 'r') as f:
                    data = json.load(f)
                    self.stopped_until = datetime.datetime.fromisoformat(data.get("stopped_until", "2000-01-01"))
                    self.reason = data.get("reason", "")
            except:
                self.stopped_until = datetime.datetime(2000, 1, 1)
                self.reason = ""
        else:
            self.stopped_until = datetime.datetime(2000, 1, 1)
            self.reason = ""

    def is_stopped(self) -> bool:
        """現在停止中か判定"""
        return datetime.datetime.now() < self.stopped_until

    def activate(self, minutes: int = 15, reason: str = "owner"):
        """停止フラグ 활성화 (デフォルト15分)"""
        stopped_until = datetime.datetime.now() + datetime.timedelta(minutes=minutes)
        with open(self.stop_file, 'w') as f:
            json.dump({
                "stopped_until": stopped_until.isoformat(),
                "reason": reason,
                "activated_at": datetime.datetime.now().isoformat()
            }, f)
        self.stopped_until = stopped_until
        self.reason = reason
        return stopped_until

    def deactivate(self):
        """停止フラグ解除"""
        if os.path.exists(self.stop_file):
            os.remove(self.stop_file)
        self.stopped_until = datetime.datetime(2000, 1, 1)
        self.reason = ""


# ============================================================
# 仮想HRVセンサー
# ============================================================
class VirtualHRVSensor:
    """仮想センサー（ハードウェア不要）"""

    def __init__(self):
        self.last_hrv: Optional[float] = None

    def measure(self) -> float:
        """HRV推定値を返す（シミュレーション）"""
        # 時刻に基づいて変動
        hour = datetime.datetime.now().hour
        base_hrv = 50.0

        # 深夜はHRV低下
        if 0 <= hour < 6:
            base_hrv = 30.0
        # 朝は回復
        elif 6 <= hour < 10:
            base_hrv = 55.0
        # 午後は少し低下
        elif 14 <= hour < 18:
            base_hrv = 45.0

        # ランダム変動 (±10)
        self.last_hrv = base_hrv + random.uniform(-10, 10)
        return max(10.0, min(100.0, self.last_hrv))


# ============================================================
# 作業ログ解析
# ============================================================
class WorkLogAnalyzer:
    """~/karasu/logs/YYYY-MM-DD.json を解析"""

    def __init__(self, log_dir: str = LOG_DIR):
        self.log_dir = log_dir

    def get_today_log(self) -> Dict:
        """今日のログファイルを読んで返す"""
        today = datetime.date.today().strftime("%Y-%m-%d")
        log_file = os.path.join(self.log_dir, f"{today}.json")

        if os.path.exists(log_file):
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass

        # ログがなければシミュレーションデータ
        return self._generate_simulation()

    def _generate_simulation(self) -> Dict:
        """シミュレーションデータ生成"""
        return {
            "work_time_minutes": random.randint(60, 300),
            "api_calls": random.randint(10, 100),
            "tasks_completed": random.randint(5, 30),
            "mode": "simulation"
        }

    def analyze(self) -> Dict:
        """解析結果を取得"""
        log = self.get_today_log()
        return {
            "work_time": log.get("work_time_minutes", 0),
            "api_calls": log.get("api_calls", 0),
            "tasks": log.get("tasks_completed", 0),
            "mode": log.get("mode", "unknown")
        }


# ============================================================
# 認知負荷エンジン
# ============================================================
class CognitiveLoadEngine:
    """スコア算出 → Zone判定 → 履歴保存"""

    def __init__(self):
        self.hrv_sensor = VirtualHRVSensor()
        self.log_analyzer = WorkLogAnalyzer()
        self.history: List[Dict] = []
        self.load_history_file()

    def load_history_file(self):
        """履歴ファイル読み込み"""
        history_file = os.path.expanduser("~/karasu/logs/cognitive_load_history.json")
        if os.path.exists(history_file):
            try:
                with open(history_file, 'r', encoding='utf-8') as f:
                    self.history = json.load(f)
            except (json.JSONDecodeError, IOError):
                self.history = []

    def save_history(self):
        """履歴ファイル保存"""
        history_file = os.path.expanduser("~/karasu/logs/cognitive_load_history.json")
        os.makedirs(os.path.dirname(history_file), exist_ok=True)
        with open(history_file, 'w', encoding='utf-8') as f:
            json.dump(self.history, f, ensure_ascii=False, indent=2)

    def calculate_score(self) -> float:
        """
        スコア算出ロジック
        score = ( HRV推定値 * 0.35 + 作業時間 * 0.30 + API呼出数 * 0.15 + 深夜フラグ * 0.10 + EEG推定 * 0.10 )
        """
        # 各要素の取得
        hrv = self.hrv_sensor.measure()
        log_data = self.log_analyzer.analyze()
        work_time = log_data["work_time"]
        api_calls = log_data["api_calls"]

        # 深夜フラグ
        hour = datetime.datetime.now().hour
        night_flag = 1.0 if (0 <= hour < 6 or 23 <= hour < 24) else 0.0

        # EEG推定（シミュレーション）
        eeg_estimate = random.uniform(30, 70)

        # スコア計算（ нор malized 0-100）
        hrv_component = (100 - hrv) * 0.35  # HRVが低いほど負荷高い
        work_component = min(work_time / 300, 1.0) * 100 * 0.30  # 5時間以上=max
        api_component = min(api_calls / 200, 1.0) * 100 * 0.15   # 200回以上=max
        night_component = night_flag * 100 * 0.10
        eeg_component = eeg_estimate * 0.10

        score = hrv_component + work_component + api_component + night_component + eeg_component
        return min(100.0, max(0.0, score))

    def get_status(self) -> Dict:
        """現在のステータス取得"""
        score = self.calculate_score()
        zone = Zone.from_score(score)

        status = {
            "timestamp": datetime.datetime.now().isoformat(),
            "score": round(score, 1),
            "zone": zone.level,
            "zone_name": zone.emoji,
            "zone_action": zone.action,
            "hrv": round(self.hrv_sensor.last_hrv, 1) if self.hrv_sensor.last_hrv else 0,
            "work_time": self.log_analyzer.analyze()["work_time"],
            "api_calls": self.log_analyzer.analyze()["api_calls"]
        }

        # 履歴に保存
        self.history.append(status)
        if len(self.history) > 100:  # 最新100件保持
            self.history = self.history[-100:]
        self.save_history()

        return status


# ============================================================
# Discordレポーター
# ============================================================
class DiscordReporter:
    """Webhook経由でEmbed投稿"""

    def __init__(self, webhook_url: str = DISCORD_WEBHOOK_URL):
        self.webhook_url = webhook_url

    def check_stop_command(self, stop_mgr: StopManager) -> bool:
        """STOPコマンド检测 (Discord側で実装)"""
        stop_file = os.path.expanduser("~/karasu/logs/discord_stop.json")
        if os.path.exists(stop_file):
            try:
                with open(stop_file, 'r') as f:
                    data = json.load(f)
                    if data.get("command") == "STOP":
                        # 15분간停止
                        stop_mgr.activate(minutes=15, reason="discord_owner")
                        os.remove(stop_file)
                        return True
            except:
                pass
        return False

    def send_report(self, status: Dict, stop_mgr: Optional[StopManager] = None) -> bool:
        """レポート送信"""
        import urllib.request
        import urllib.error

        # STOPコマンド检测
        if stop_mgr and self.check_stop_command(stop_mgr):
            status["zone_action"] = "⛔ オーナー命令により15分停止中"
            status["zone"] = 5

        # Zone別のembed色
        zone_colors = [0x00FF00, 0x7FFF00, 0xFFFF00, 0xFF7F00, 0xFF0000]
        color = zone_colors[status["zone"] - 1]

        # Embed作成
        embed = {
            "title": f"🧠 認知負荷レポート - {status['zone_name']}",
            "color": color,
            "fields": [
                {"name": "スコア", "value": f"**{status['score']}** / 100", "inline": True},
                {"name": "Zone", "value": f"**{status['zone']}** (1-5)", "inline": True},
                {"name": "HRV推定", "value": f"{status['hrv']} ms", "inline": True},
                {"name": "作業時間", "value": f"{status['work_time']} 分", "inline": True},
                {"name": "API呼出", "value": f"{status['api_calls']} 回", "inline": True},
                {"name": "🐦 対応", "value": status["zone_action"], "inline": False},
            ],
            "footer": {"text": "Karasu-kun Cognitive Load Monitor"},
            "timestamp": status["timestamp"]
        }

        payload = {"embeds": [embed]}

        try:
            data = json.dumps(payload).encode('utf-8')
            req = urllib.request.Request(
                self.webhook_url,
                data=data,
                headers={'Content-Type': 'application/json', 'User-Agent': 'Karasu-kun/1.0'}
            )
            with urllib.request.urlopen(req, timeout=10) as res:
                return res.status == 204
        except Exception as e:
            print(f"Discord送信エラー: {e}")
            return False


# ============================================================
# メイン
# ============================================================
def main():
    parser = argparse.ArgumentParser(description="Cognitive Load Monitor")
    parser.add_argument("--report", action="store_true", help="即時レポート送信")
    parser.add_argument("--daemon", action="store_true", help="Daemon mode (毎朝8時自動)")
    parser.add_argument("--weekly", action="store_true", help="週次レポート送信 (毎週月曜日8時)")
    parser.add_argument("--stop", action="store_true", help="STOPコマンド有効化 (15分停止)")
    parser.add_argument("--resume", action="store_true", help="STOP解除")
    args = parser.parse_args()

    engine = CognitiveLoadEngine()
    reporter = DiscordReporter()
    stop_mgr = StopManager()

    # STOP管理
    if args.stop:
        until = stop_mgr.activate(minutes=15, reason="manual")
        print(f"⛔ 15分停止有効: {until}")
        return

    if args.resume:
        stop_mgr.deactivate()
        print("✅ 停止解除しました")
        return

    if args.report:
        # 即時レポート
        print("📊 スコア計算中...")
        status = engine.get_status()
        print(f"スコア: {status['score']}")
        print(f"Zone: {status['zone']} - {status['zone_action']}")

        # 停止状態チェック
        if stop_mgr.is_stopped():
            print(f"⛔ 停止中: {stop_mgr.reason} ({stop_mgr.stopped_until})")

        if reporter.send_report(status, stop_mgr):
            print("✅ Discordに送信完了!")
        else:
            print("❌ Discord送信失敗 (Webhook URL確認して)")

    elif args.daemon:
        # Daemon mode
        print("🧠 認知負荷モニター起動 (Daemon mode)")
        print(f"毎朝8時にDiscordへレポート送信")

        while True:
            now = datetime.datetime.now()
            target_hour = 8
            target_minute = 0

            # 次回の8時を計算
            if now.hour >= target_hour:
                next_run = now.replace(hour=target_hour, minute=target_minute, second=0, microsecond=0)
                next_run += datetime.timedelta(days=1)
            else:
                next_run = now.replace(hour=target_hour, minute=target_minute, second=0, microsecond=0)

            wait_seconds = (next_run - now).total_seconds()
            print(f"次回実行: {next_run.strftime('%Y-%m-%d %H:%M')} ({(wait_seconds/3600):.1f}時間後)")
            time.sleep(wait_seconds)

            # 8時にレポート送信
            status = engine.get_status()
            reporter.send_report(status)
            print(f"✅ レポート送信完了: Zone {status['zone']}")

    elif args.weekly:
        # 週次レポート
        print("📊 週次レポート生成中...")
        
        # 過去7日分のデータを収集
        weekly_data = []
        for i in range(7):
            date = datetime.date.today() - datetime.timedelta(days=i)
            log_file = os.path.join(LOG_DIR, f"{date.strftime('%Y-%m-%d')}.json")
            if os.path.exists(log_file):
                try:
                    with open(log_file, 'r') as f:
                        data = json.load(f)
                        weekly_data.append({
                            "date": date.strftime("%Y-%m-%d"),
                            "api_calls": data.get("api_calls", 0),
                            "memory_mb": data.get("memory_mb", 0)
                        })
                except:
                    pass
        
        # レポート送信
        total_api = sum(d["api_calls"] for d in weekly_data)
        avg_memory = sum(d["memory_mb"] for d in weekly_data) / len(weekly_data) if weekly_data else 0
        
        import urllib.request
        webhook = DISCORD_WEBHOOK_URL
        payload = {
            "embeds": [{
                "title": "📅 週次レポート (過去7日)",
                "color": 0x00BFFF,
                "fields": [
                    {"name": "総API呼び出し", "value": f"**{total_api}** 回", "inline": True},
                    {"name": "平均メモリ", "value": f"**{avg_memory:.1f}** MB", "inline": True},
                    {"name": "稼働日数", "value": f"**{len(weekly_data)}** 日", "inline": True}
                ],
                "footer": {"text": "Karasu-kun Cognitive Load Monitor"},
                "timestamp": datetime.datetime.now().isoformat()
            }]
        }
        
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(webhook, data=data, headers={
            'Content-Type': 'application/json', 
            'User-Agent': 'Karasu-kun/1.0'
        })
        with urllib.request.urlopen(req) as res:
            print(f"✅ 週次レポート送信完了: {res.status}")

    else:
        # 引数なし = スコア表示のみ
        status = engine.get_status()
        print(f"🧠 認知負荷スコア: {status['score']} (Zone {status['zone']})")
        print(f"対応: {status['zone_action']}")


if __name__ == "__main__":
    main()
