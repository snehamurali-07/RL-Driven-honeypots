"""Log parser for Cowrie-compatible JSON and SQLite honeypot databases.

Extracts structured session telemetry, command logs, authentication attempts,
and RL actions into clean Pandas DataFrames for statistical analysis.
"""

from __future__ import annotations
import json
import os
import sqlite3
from typing import Dict, List, Any, Optional
import pandas as pd


class HoneypotLogParser:
    """Parses raw honeypot events into structured analytical datasets."""

    def __init__(self, json_log_path: str = "honeypot/logs/cowrie.json", db_path: str = "data/honeypot.db"):
        self.json_log_path = json_log_path
        self.db_path = db_path

    def parse_json_logs(self) -> pd.DataFrame:
        """Parse Cowrie-style newline-delimited JSON logs."""
        if not os.path.exists(self.json_log_path):
            return pd.DataFrame()

        records: List[Dict[str, Any]] = []
        with open(self.json_log_path, "r", encoding="utf-8") as f:
            for line in f:
                line_clean = line.strip()
                if not line_clean:
                    continue
                try:
                    event = json.loads(line_clean)
                    records.append(event)
                except Exception:
                    continue

        if not records:
            return pd.DataFrame()

        df = pd.DataFrame(records)
        if "timestamp" in df.columns:
            df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
        return df

    def get_session_summary_from_db(self) -> pd.DataFrame:
        """Retrieve aggregated session statistics from SQLite database."""
        if not os.path.exists(self.db_path):
            return pd.DataFrame()

        try:
            conn = sqlite3.connect(self.db_path)
            query = """
                SELECT 
                    s.session_id,
                    s.source_ip,
                    s.start_time,
                    s.end_time,
                    (s.end_time - s.start_time) AS duration_seconds,
                    s.total_commands,
                    s.policy_type,
                    COUNT(c.id) AS recorded_commands,
                    AVG(c.delay_applied) AS avg_delay
                FROM sessions s
                LEFT JOIN commands c ON s.session_id = c.session_id
                GROUP BY s.session_id
                ORDER BY s.start_time DESC
            """
            df = pd.read_sql_query(query, conn)
            conn.close()
            return df
        except Exception:
            return pd.DataFrame()

    def get_commands_from_db(self, session_id: Optional[str] = None) -> pd.DataFrame:
        """Retrieve command records from SQLite database."""
        if not os.path.exists(self.db_path):
            return pd.DataFrame()

        try:
            conn = sqlite3.connect(self.db_path)
            if session_id:
                query = "SELECT * FROM commands WHERE session_id = ? ORDER BY timestamp ASC"
                df = pd.read_sql_query(query, conn, params=(session_id,))
            else:
                query = "SELECT * FROM commands ORDER BY timestamp ASC"
                df = pd.read_sql_query(query, conn)
            conn.close()
            return df
        except Exception:
            return pd.DataFrame()


if __name__ == "__main__":
    parser = HoneypotLogParser()
    df_sessions = parser.get_session_summary_from_db()
    print(f"[+] Loaded {len(df_sessions)} sessions from database.")
