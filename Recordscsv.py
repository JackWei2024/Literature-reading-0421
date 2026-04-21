"""
生成实验记录 CSV 模板（单表）。

用法:
  python Recordscsv.py

输出:
  experiment_records_template.csv
"""

from __future__ import annotations

import csv
import json
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd


FIELDS = [
    # ===================== 被试与条件 =====================
    "record_id",
    "initial_pid",
    "final_pid",
    "pid_match",
    "final_input_if_mismatch",
    "exp_mode",
    "mode_trigger_rule",
    "mode_trigger_last_digit",
    "experiment_start_ts",
    "experiment_end_ts",
    "experiment_total_duration_sec",
    # 各阶段进入/退出/时长（总览）
    "phase_intro_start_ts",
    "phase_intro_end_ts",
    "phase_intro_duration_sec",
    "phase_reading_total_start_ts",
    "phase_reading_total_end_ts",
    "phase_reading_total_duration_sec",
    "phase_question_total_start_ts",
    "phase_question_total_end_ts",
    "phase_question_total_duration_sec",
    "phase3_start_ts",
    "phase3_end_ts",
    "phase3_duration_sec",
    "phase4_start_ts",
    "phase4_end_ts",
    "phase4_duration_sec",
    "phase5_start_ts",
    "phase5_end_ts",
    "phase5_duration_sec",
    "phase6_start_ts",
    "phase6_end_ts",
    "phase6_duration_sec",
    # ===================== 材料呈现 =====================
    "article_round0_id",
    "article_round0_title",
    "article_round1_id",
    "article_round1_title",
    "article_round2_id",
    "article_round2_title",
    "presentation_order_json",
    "summary_expanded_any",
    "summary_expand_count",
    # 模式2强制问题信息（每轮）
    "mode2_forced_q_round0_index",
    "mode2_forced_q_round0_text",
    "mode2_forced_q_round0_delay_ms",
    "mode2_forced_q_round1_index",
    "mode2_forced_q_round1_text",
    "mode2_forced_q_round1_delay_ms",
    "mode2_forced_q_round2_index",
    "mode2_forced_q_round2_text",
    "mode2_forced_q_round2_delay_ms",
    # ===================== 阅读阶段（每轮） =====================
    "read_round0_start_ts",
    "read_round0_end_ts",
    "read_round0_duration_sec",
    "read_round0_scroll_to_bottom",
    "read_round0_max_scroll_depth_pct",
    "read_round0_scroll_event_count",
    "read_round1_start_ts",
    "read_round1_end_ts",
    "read_round1_duration_sec",
    "read_round1_scroll_to_bottom",
    "read_round1_max_scroll_depth_pct",
    "read_round1_scroll_event_count",
    "read_round2_start_ts",
    "read_round2_end_ts",
    "read_round2_duration_sec",
    "read_round2_scroll_to_bottom",
    "read_round2_max_scroll_depth_pct",
    "read_round2_scroll_event_count",
    # ===================== 提问/AI互动（每轮） =====================
    # 建议 JSON 结构:
    # [{"question_text":"...","submitted_ts":"...","latency_sec":1.2,"q_order":1,"q_type":"forced|free"}]
    "qa_round0_questions_json",
    # 建议 JSON 结构:
    # [{"question_index":1,"answer_raw":"...","answer_display":"...","answer_ts":"..."}]
    "qa_round0_answers_json",
    "qa_round0_ai_expand_count",
    "qa_round0_ai_expand_duration_sec",
    "qa_round0_api_fail_count",
    "qa_round0_api_error_messages_json",
    "qa_round0_retry_count",
    "qa_round0_final_success",
    "qa_round1_questions_json",
    "qa_round1_answers_json",
    "qa_round1_ai_expand_count",
    "qa_round1_ai_expand_duration_sec",
    "qa_round1_api_fail_count",
    "qa_round1_api_error_messages_json",
    "qa_round1_retry_count",
    "qa_round1_final_success",
    "qa_round2_questions_json",
    "qa_round2_answers_json",
    "qa_round2_ai_expand_count",
    "qa_round2_ai_expand_duration_sec",
    "qa_round2_api_fail_count",
    "qa_round2_api_error_messages_json",
    "qa_round2_retry_count",
    "qa_round2_final_success",
    # ===================== 阶段三（未来研究方向） =====================
    # 原始行（含空行）与过滤后行，均可存 JSON 数组
    "phase3_rows_raw_json",
    "phase3_rows_filtered_json",
    "phase3_submit_ts",
    "phase3_submit_duration_sec",
    # ===================== 阶段四（研究方案概要） =====================
    "phase4_core_question_text",
    "phase4_theory_logic_text",
    "phase4_experiment_design_text",
    "phase4_total_char_count",
    "phase4_submit_ts",
    "phase4_submit_duration_sec",
    # ===================== 阶段五（表层测试） =====================
    # 建议 JSON 结构:
    # [{"round":0,"article_title":"...","question_id":"q1_1","selected_option":"B","is_correct":true}]
    "phase5_answers_json",
    "phase5_score",
    "phase5_total",
    "phase5_submit_ts",
    "phase5_submit_duration_sec",
    # ===================== 阶段六（深层测试） =====================
    "phase6_answer_text",
    "phase6_char_count",
    "phase6_submit_ts",
    "phase6_submit_duration_sec",
]


def _field_zh(field: str) -> str:
    """将字段名映射为中文含义，用于 CSV 第二行说明。"""
    explicit = {
        "record_id": "记录ID",
        "initial_pid": "初始被试编号",
        "final_pid": "最终被试编号",
        "pid_match": "两次编号是否一致",
        "final_input_if_mismatch": "不一致时最终输入编号",
        "exp_mode": "实验模式（1/2）",
        "mode_trigger_rule": "分组触发规则",
        "mode_trigger_last_digit": "触发用编号末位",
        "experiment_start_ts": "实验开始时间戳",
        "experiment_end_ts": "实验结束时间戳",
        "experiment_total_duration_sec": "实验总时长（秒）",
        "phase_intro_start_ts": "实验说明阶段开始时间",
        "phase_intro_end_ts": "实验说明阶段结束时间",
        "phase_intro_duration_sec": "实验说明阶段时长（秒）",
        "phase_reading_total_start_ts": "阅读总阶段开始时间",
        "phase_reading_total_end_ts": "阅读总阶段结束时间",
        "phase_reading_total_duration_sec": "阅读总阶段时长（秒）",
        "phase_question_total_start_ts": "提问总阶段开始时间",
        "phase_question_total_end_ts": "提问总阶段结束时间",
        "phase_question_total_duration_sec": "提问总阶段时长（秒）",
        "phase3_start_ts": "阶段三开始时间",
        "phase3_end_ts": "阶段三结束时间",
        "phase3_duration_sec": "阶段三时长（秒）",
        "phase4_start_ts": "阶段四开始时间",
        "phase4_end_ts": "阶段四结束时间",
        "phase4_duration_sec": "阶段四时长（秒）",
        "phase5_start_ts": "阶段五开始时间",
        "phase5_end_ts": "阶段五结束时间",
        "phase5_duration_sec": "阶段五时长（秒）",
        "phase6_start_ts": "阶段六开始时间",
        "phase6_end_ts": "阶段六结束时间",
        "phase6_duration_sec": "阶段六时长（秒）",
        "article_round0_id": "文献0 ID",
        "article_round0_title": "文献0 标题",
        "article_round1_id": "文献1 ID",
        "article_round1_title": "文献1 标题",
        "article_round2_id": "文献2 ID",
        "article_round2_title": "文献2 标题",
        "presentation_order_json": "文献呈现顺序（JSON）",
        "summary_expanded_any": "是否展开过总结",
        "summary_expand_count": "总结展开次数",
        "phase3_rows_raw_json": "阶段三原始行（JSON）",
        "phase3_rows_filtered_json": "阶段三过滤后行（JSON）",
        "phase3_submit_ts": "阶段三提交时间",
        "phase3_submit_duration_sec": "阶段三提交耗时（秒）",
        "phase4_core_question_text": "阶段四核心问题文本",
        "phase4_theory_logic_text": "阶段四理论逻辑文本",
        "phase4_experiment_design_text": "阶段四实验设计文本",
        "phase4_total_char_count": "阶段四总字数",
        "phase4_submit_ts": "阶段四提交时间",
        "phase4_submit_duration_sec": "阶段四提交耗时（秒）",
        "phase5_answers_json": "阶段五答案明细（JSON）",
        "phase5_score": "阶段五得分",
        "phase5_total": "阶段五总题数",
        "phase5_submit_ts": "阶段五提交时间",
        "phase5_submit_duration_sec": "阶段五提交耗时（秒）",
        "phase6_answer_text": "阶段六回答文本",
        "phase6_char_count": "阶段六字数",
        "phase6_submit_ts": "阶段六提交时间",
        "phase6_submit_duration_sec": "阶段六提交耗时（秒）",
    }
    if field in explicit:
        return explicit[field]

    # 通用模式字段自动翻译
    if field.startswith("mode2_forced_q_round"):
        suffix = field.replace("mode2_forced_q_round", "")
        round_idx, sub = suffix.split("_", 1)
        sub_map = {"index": "题号", "text": "文本", "delay_ms": "延迟毫秒"}
        return f"模式2强制问题-轮次{round_idx}-{sub_map.get(sub, sub)}"
    if field.startswith("read_round"):
        suffix = field.replace("read_round", "")
        round_idx, sub = suffix.split("_", 1)
        sub_map = {
            "start_ts": "开始时间",
            "end_ts": "结束时间",
            "duration_sec": "时长秒",
            "scroll_to_bottom": "是否滚到底",
            "max_scroll_depth_pct": "最大滚动深度百分比",
            "scroll_event_count": "滚动事件次数",
        }
        return f"阅读轮次{round_idx}-{sub_map.get(sub, sub)}"
    if field.startswith("qa_round"):
        suffix = field.replace("qa_round", "")
        round_idx, sub = suffix.split("_", 1)
        sub_map = {
            "questions_json": "问题列表JSON",
            "answers_json": "回答列表JSON",
            "ai_expand_count": "AI展开次数",
            "ai_expand_duration_sec": "AI展开时长秒",
            "api_fail_count": "API失败次数",
            "api_error_messages_json": "API错误信息JSON",
            "retry_count": "重试次数",
            "final_success": "最终是否成功",
        }
        return f"提问轮次{round_idx}-{sub_map.get(sub, sub)}"

    return field


def _field_zh_row() -> dict[str, str]:
    return {f: _field_zh(f) for f in FIELDS}


def create_template_csv(
    output_path: str | Path = "experiment_records_template.csv",
    write_blank_row: bool = True,
) -> Path:
    """创建单表 CSV 模板。"""
    out = Path(output_path)
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerow(_field_zh_row())
        if write_blank_row:
            writer.writerow({k: "" for k in FIELDS})
    return out


def _to_dt(v) -> datetime | None:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, datetime):
        return v
    if isinstance(v, str) and v.strip() == "":
        return None
    try:
        return pd.to_datetime(v).to_pydatetime()
    except Exception:
        return None


def _dt_to_str(dt: datetime | None) -> str:
    if dt is None:
        return ""
    return dt.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def _duration_sec(start: datetime | None, end: datetime | None) -> str:
    if not start or not end:
        return ""
    return str(int((end - start).total_seconds()))


def _safe_json_loads(s) -> dict:
    if s is None or (isinstance(s, float) and pd.isna(s)):
        return {}
    if isinstance(s, dict):
        return s
    try:
        return json.loads(str(s))
    except Exception:
        return {}


def _char_count(s: str) -> int:
    return len("".join(str(s).split()))

def _normalize_text(v) -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    s = str(v)
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    return s.replace("\n", "\\n")


def build_records_from_logs_xlsx(xlsx_path: str | Path) -> list[dict[str, str]]:
    xlsx_path = Path(xlsx_path)
    df = pd.read_excel(xlsx_path, sheet_name=0)
    df = df.rename(columns={c: c.strip() for c in df.columns})
    needed = {"pid", "event_type", "payload", "created_at"}
    missing = needed - set(df.columns)
    if missing:
        raise ValueError(f"XLSX 缺少必要列: {sorted(missing)}")

    df["created_at_dt"] = df["created_at"].apply(_to_dt)

    records: list[dict[str, str]] = []
    for pid, g in df.groupby("pid"):
        g = g.sort_values("created_at_dt")
        pid_str = str(pid)
        record: dict[str, str] = {k: "" for k in FIELDS}
        record["record_id"] = pid_str
        record["initial_pid"] = pid_str
        record["final_pid"] = pid_str
        record["pid_match"] = "true"
        record["final_input_if_mismatch"] = ""

        last_digit = None
        for ch in reversed(pid_str.strip()):
            if ch.isdigit():
                last_digit = int(ch)
                break
        record["mode_trigger_rule"] = "pid_last_digit_odd -> mode2 else mode1"
        record["mode_trigger_last_digit"] = "" if last_digit is None else str(last_digit)
        exp_mode = 2 if (last_digit is not None and last_digit % 2 == 1) else 1
        record["exp_mode"] = str(exp_mode)

        start_dt = g["created_at_dt"].min()
        end_dt = g["created_at_dt"].max()
        record["experiment_start_ts"] = _dt_to_str(start_dt)
        record["experiment_end_ts"] = _dt_to_str(end_dt)
        record["experiment_total_duration_sec"] = _duration_sec(start_dt, end_dt)

        exp_start = g[g["event_type"] == "experiment_start"].head(1)
        if len(exp_start) == 1:
            payload = _safe_json_loads(exp_start.iloc[0]["payload"])
            files = payload.get("files") or []
            if isinstance(files, list):
                if len(files) > 0:
                    record["article_round0_title"] = str(files[0])
                if len(files) > 1:
                    record["article_round1_title"] = str(files[1])
                if len(files) > 2:
                    record["article_round2_title"] = str(files[2])
                record["presentation_order_json"] = json.dumps(
                    [{"round": i, "title": str(t)} for i, t in enumerate(files[:3])],
                    ensure_ascii=False,
                )

        record["summary_expanded_any"] = ""
        record["summary_expand_count"] = ""

        reading_done = g[g["event_type"] == "reading_done"].copy()
        for _, row in reading_done.iterrows():
            payload = _safe_json_loads(row["payload"])
            r = payload.get("round")
            sec = payload.get("read_time_sec")
            dt = row["created_at_dt"]
            if r is None or dt is None:
                continue
            try:
                r_int = int(r)
            except Exception:
                continue
            try:
                sec_int = int(sec)
            except Exception:
                sec_int = None
            start_r = dt - timedelta(seconds=sec_int) if sec_int is not None else None
            record[f"read_round{r_int}_start_ts"] = _dt_to_str(start_r)
            record[f"read_round{r_int}_end_ts"] = _dt_to_str(dt)
            record[f"read_round{r_int}_duration_sec"] = "" if sec_int is None else str(sec_int)

        read_starts = []
        read_ends = []
        for r in range(3):
            s = _to_dt(record.get(f"read_round{r}_start_ts"))
            e = _to_dt(record.get(f"read_round{r}_end_ts"))
            if s:
                read_starts.append(s)
            if e:
                read_ends.append(e)
        record["phase_reading_total_start_ts"] = _dt_to_str(min(read_starts) if read_starts else None)
        record["phase_reading_total_end_ts"] = _dt_to_str(max(read_ends) if read_ends else None)
        record["phase_reading_total_duration_sec"] = _duration_sec(
            min(read_starts) if read_starts else None,
            max(read_ends) if read_ends else None,
        )

        questions = g[g["event_type"] == "question"].copy()
        answers = g[g["event_type"] == "ai_answer"].copy()
        answer_failed = g[g["event_type"] == "ai_answer_failed"].copy()

        for r in range(3):
            qs = []
            ans = []
            fail_msgs = []
            q_round = questions[questions["payload"].astype(str).str.contains(f'"round":{r}')].copy()
            a_round = answers[answers["payload"].astype(str).str.contains(f'"round":{r}')].copy()
            f_round = answer_failed[answer_failed["payload"].astype(str).str.contains(f'"round":{r}')].copy()

            for _, row in q_round.iterrows():
                p = _safe_json_loads(row["payload"])
                qi = p.get("qi")
                q_text = p.get("question")
                q_time = p.get("q_time_sec")
                is_ai_q = p.get("is_ai_q")
                qs.append(
                    {
                        "question_text": _normalize_text(q_text),
                        "submitted_ts": _dt_to_str(row["created_at_dt"]),
                        "latency_sec": q_time,
                        "q_order": (int(qi) + 1) if isinstance(qi, (int, float)) else qi,
                        "q_type": "forced" if is_ai_q else "free",
                    }
                )

            for _, row in a_round.iterrows():
                p = _safe_json_loads(row["payload"])
                ans.append(
                    {
                        "question": _normalize_text(p.get("question")),
                        "answer_raw": _normalize_text(p.get("answer")),
                        "answer_display": _normalize_text(p.get("answer")),
                        "answer_ts": _dt_to_str(row["created_at_dt"]),
                    }
                )

            for _, row in f_round.iterrows():
                p = _safe_json_loads(row["payload"])
                msg = p.get("error") or p.get("message") or row.get("payload")
                fail_msgs.append(_normalize_text(msg))

            record[f"qa_round{r}_questions_json"] = json.dumps(qs, ensure_ascii=False)
            record[f"qa_round{r}_answers_json"] = json.dumps(ans, ensure_ascii=False)
            record[f"qa_round{r}_api_fail_count"] = str(len(fail_msgs)) if fail_msgs else "0"
            record[f"qa_round{r}_api_error_messages_json"] = json.dumps(fail_msgs, ensure_ascii=False)
            record[f"qa_round{r}_retry_count"] = str(len(fail_msgs)) if fail_msgs else "0"
            record[f"qa_round{r}_final_success"] = "true" if len(ans) >= len(qs) and len(qs) > 0 else ("true" if len(ans) > 0 else "false")

        q_starts = []
        q_ends = []
        for _, row in questions.iterrows():
            p = _safe_json_loads(row["payload"])
            qt = p.get("q_time_sec")
            dt = row["created_at_dt"]
            if dt is None:
                continue
            try:
                qt_int = int(qt)
            except Exception:
                qt_int = None
            if qt_int is not None:
                q_starts.append(dt - timedelta(seconds=qt_int))
            q_ends.append(dt)
        record["phase_question_total_start_ts"] = _dt_to_str(min(q_starts) if q_starts else None)
        record["phase_question_total_end_ts"] = _dt_to_str(max(q_ends) if q_ends else None)
        record["phase_question_total_duration_sec"] = _duration_sec(min(q_starts) if q_starts else None, max(q_ends) if q_ends else None)

        phase3 = g[g["event_type"] == "future_directions_submitted"].tail(1)
        if len(phase3) == 1:
            p = _safe_json_loads(phase3.iloc[0]["payload"])
            directions = p.get("directions") or []
            record["phase3_rows_filtered_json"] = json.dumps([_normalize_text(x) for x in directions], ensure_ascii=False)
            record["phase3_submit_ts"] = _dt_to_str(phase3.iloc[0]["created_at_dt"])

        phase4 = g[g["event_type"] == "proposal_submitted"].tail(1)
        if len(phase4) == 1:
            p = _safe_json_loads(phase4.iloc[0]["payload"])
            qtxt = p.get("question", "")
            ltxt = p.get("logic", "")
            dtxt = p.get("design", "")
            record["phase4_core_question_text"] = _normalize_text(qtxt)
            record["phase4_theory_logic_text"] = _normalize_text(ltxt)
            record["phase4_experiment_design_text"] = _normalize_text(dtxt)
            record["phase4_total_char_count"] = str(_char_count(str(qtxt) + str(ltxt) + str(dtxt)))
            record["phase4_submit_ts"] = _dt_to_str(phase4.iloc[0]["created_at_dt"])

        phase5 = g[g["event_type"] == "quiz_submitted"].tail(1)
        if len(phase5) == 1:
            p = _safe_json_loads(phase5.iloc[0]["payload"])
            answers_list = p.get("answers") or []
            record["phase5_answers_json"] = json.dumps(answers_list, ensure_ascii=False)
            score = p.get("score")
            record["phase5_score"] = "" if score is None else str(score)
            record["phase5_total"] = str(len(answers_list)) if isinstance(answers_list, list) else ""
            record["phase5_submit_ts"] = _dt_to_str(phase5.iloc[0]["created_at_dt"])

        phase6 = g[g["event_type"] == "deep_test_submitted"].tail(1)
        if len(phase6) == 1:
            p = _safe_json_loads(phase6.iloc[0]["payload"])
            ans_text = _normalize_text(p.get("answer", ""))
            record["phase6_answer_text"] = ans_text
            record["phase6_char_count"] = str(_char_count(ans_text))
            record["phase6_submit_ts"] = _dt_to_str(phase6.iloc[0]["created_at_dt"])

        records.append(record)

    return records


def write_records_to_csv(records: list[dict[str, str]], output_csv: str | Path) -> Path:
    out = Path(output_csv)
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerow(_field_zh_row())
        for r in records:
            writer.writerow({k: r.get(k, "") for k in FIELDS})
    return out


if __name__ == "__main__":
    xlsx = Path("Record1.xlsx")
    if xlsx.exists():
        records = build_records_from_logs_xlsx(xlsx)
        out_file = write_records_to_csv(records, "experiment_records_template.csv")
        print(f"已写入: {out_file.resolve()}")
    else:
        out_file = create_template_csv()
        print(f"模板已生成: {out_file.resolve()}")
