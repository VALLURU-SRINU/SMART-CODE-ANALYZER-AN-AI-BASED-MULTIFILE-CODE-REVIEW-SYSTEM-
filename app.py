"""
app.py — Smart Code Analyzer
Pages: Dashboard (landing + last prediction), Analyze (ZIP or single file),
History (CSV on Google Drive or local, with delete).

Run:  streamlit run app.py
"""

import json
import os
import re
import tempfile
from html import escape
from typing import Any

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

import history
import theme
from analyzer import analyze_code_with_fallback
from extractor import detect_language, extract_zip_safely, read_code_file

load_dotenv()

PAGE_SIZE = 8
MAX_SINGLE_FILE_BYTES = 1_000_000

# single-file uploads: extension -> language
CODE_TYPES = {
    ".py": "python", ".js": "javascript", ".jsx": "jsx", ".mjs": "javascript",
    ".cjs": "javascript", ".ts": "typescript", ".tsx": "tsx", ".java": "java",
    ".c": "c", ".h": "c", ".cpp": "cpp", ".hpp": "cpp", ".cc": "cpp",
    ".cs": "csharp", ".go": "go", ".rb": "ruby", ".php": "php", ".rs": "rust",
    ".kt": "kotlin", ".swift": "swift", ".dart": "dart", ".r": "r",
    ".sql": "sql", ".sh": "bash", ".html": "html", ".css": "css",
    ".scss": "scss", ".vue": "html",
}

st.set_page_config(page_title="Smart Code Analyzer", page_icon="◼️", layout="wide")
theme.inject()

# -------------------------------------------------------------
# Session state
# -------------------------------------------------------------
DEFAULTS: dict[str, Any] = {
    "project": None,        # {"name", "is_zip", "files": {path: {"code","lang","error"}}}
    "upload_error": "",
    "uploader_version": 0,  # changing it gives a fresh, empty file uploader
    "selected": [],
    "max_files": 10,
    "results": {},          # {path: {"result", "notes", "model"}}
    "flash": [],            # [(kind, message)] shown after the next rerun
    "hist_selected": set(),
    "hist_page": 0,
    "hist_query": "",
    "focus_id": None,
}
for _key, _value in DEFAULTS.items():
    st.session_state.setdefault(_key, _value)
state = st.session_state


def flash(kind: str, message: str) -> None:
    state.flash.append((kind, message))


def show_flash() -> None:
    for kind, message in state.flash:
        getattr(st, kind)(message)
    state.flash = []


def load_history() -> list[dict[str, Any]] | None:
    """None means the history could not be read (an error is already shown)."""
    try:
        return history.load()
    except history.HistoryError as e:
        st.error(str(e))
        return None


def md(text: str) -> str:
    """Escape markdown, so a name like __init__.py is shown as written."""
    return re.sub(r"([\\`*_\[\]<>~#$|:])", r"\\\1", str(text))


def score_text(score: int | None) -> str:
    return "N/A" if score is None else f"{score}/100"


# -------------------------------------------------------------
# Shared result view
# -------------------------------------------------------------
def render_findings(result: dict[str, Any]) -> None:
    bugs = result.get("bugs", [])
    errors = result.get("errors", [])
    recs = result.get("recommendations", [])
    checked = result.get("status", "ok") == "ok"

    tab_bugs, tab_errors, tab_recs = st.tabs(
        [f"Bugs ({len(bugs)})", f"Errors ({len(errors)})",
         f"Recommendations ({len(recs)})"]
    )
    with tab_bugs:
        if not bugs:
            if checked:
                st.success("No bugs detected.")
            else:
                st.info("No bugs listed, but the file was not fully checked.")
        for b in bugs:
            with st.container(border=True):
                theme.html(
                    f"{theme.tag(b.get('severity', ''))} "
                    f"<b>Line {escape(str(b.get('line', '?')))}</b>"
                )
                st.markdown(f"**{b.get('issue', 'Issue')}**")
                st.markdown(f"**Suggested fix:** {b.get('fix', 'N/A')}")
                if b.get("real_world_impact"):
                    st.markdown(f"**Real-world impact:** {b['real_world_impact']}")
    with tab_errors:
        if not errors:
            if checked:
                st.success("No errors detected.")
            else:
                st.info("No errors listed, but the file was not fully checked.")
        for e in errors:
            with st.container(border=True):
                st.markdown(f"**Line {e.get('line', '?')}: {e.get('error', 'Error')}**")
                st.markdown(e.get("explanation", ""))
    with tab_recs:
        if not recs:
            st.info("No recommendations for this file.")
        for r in recs:
            with st.container(border=True):
                theme.html(theme.tag(r.get("priority", ""), f"{r.get('priority', '')} priority"))
                st.markdown(f"**{r.get('title', 'Recommendation')}**")
                if r.get("detail"):
                    st.markdown(r["detail"])
                if r.get("real_world_impact"):
                    st.markdown(f"**Real-world impact:** {r['real_world_impact']}")


def build_markdown_report(results: dict[str, dict[str, Any]]) -> str:
    all_results = [info["result"] for info in results.values()]
    lines = [
        "# Smart Code Analyzer — Report",
        f"\nGenerated: {history.now().isoformat(timespec='seconds')}\n",
        f"- Files: **{len(results)}**",
        f"- Total bugs: **{sum(len(r.get('bugs', [])) for r in all_results)}**",
        f"- Total errors: **{sum(len(r.get('errors', [])) for r in all_results)}**",
    ]
    for name, info in results.items():
        r = info["result"]
        lines.append(f"\n---\n\n## `{name}`\n")
        lines.append(f"- Score: **{score_text(r.get('overall_score'))}**")
        lines.append(f"- Status: {r.get('status', 'ok')}")
        if info.get("notes"):
            lines.append(f"- Notes: {info['notes']}")
        if r.get("bugs"):
            lines.append("\n### Bugs")
            for b in r["bugs"]:
                lines.append(
                    f"- **Line {b['line']}** [{b['severity'].upper()}] {b['issue']}\n"
                    f"  - Fix: {b['fix']}\n"
                    f"  - Real-world impact: {b['real_world_impact']}"
                )
        if r.get("errors"):
            lines.append("\n### Errors")
            for e in r["errors"]:
                lines.append(f"- **Line {e['line']}** {e['error']} — {e['explanation']}")
        if r.get("recommendations"):
            lines.append("\n### Recommendations")
            for rec in r["recommendations"]:
                lines.append(
                    f"- **{rec['title']}** ({rec['priority']} priority)\n"
                    f"  - {rec['detail']}\n"
                    f"  - Real-world impact: {rec['real_world_impact']}"
                )
    return "\n".join(lines)


# -------------------------------------------------------------
# Dashboard
# -------------------------------------------------------------
def dashboard_page() -> None:
    theme.html('<div class="center eyebrow rise">Groq powered code review</div>')
    theme.text_pressure("CODE ANALYZER")
    theme.html(
        '<p class="lead rise" style="--d:.4s">Upload a ZIP project or a single code file. '
        "Get bugs, errors and clear recommendations with their real-world impact.</p>"
    )
    with st.container(key="cta", horizontal=True, horizontal_alignment="center"):
        if st.button("Start analyzing →", type="primary"):
            st.switch_page(PAGE_ANALYZE)
        if st.button("View history"):
            st.switch_page(PAGE_HISTORY)

    words = ["Find bugs", "Fix errors", "Score quality", "Learn the impact", "Ship safer"]
    track = "".join(f"<span>{w} ◆</span>" for w in words) * 4
    theme.html(f'<div class="marquee" aria-hidden="true"><div>{track}</div></div>')

    records = load_history()
    if records:
        _dashboard_last(records[0])
        _dashboard_stats(records)
    elif records is not None:
        theme.html(
            '<div class="panel center rise"><div class="eyebrow">Last prediction</div>'
            "<h2>Nothing analyzed yet</h2><p class='meta'>Your latest result will "
            "appear here after the first analysis.</p></div>"
        )

    theme.html(
        '<div class="hairline"></div>'
        '<div class="quote">Good code is code you can <em>trust</em>.</div>'
        '<div class="grid3">'
        '<div class="card rise"><div class="shape"></div><h3>Bugs</h3><p>Logic mistakes, '
        "runtime failures and edge cases, with a suggested fix.</p></div>"
        '<div class="card rise" style="--d:.12s"><div class="shape circle"></div><h3>Errors'
        "</h3><p>Syntax issues, wrong API usage and unsafe operations, explained.</p></div>"
        '<div class="card rise" style="--d:.24s"><div class="shape diamond"></div><h3>'
        "Recommendations</h3><p>Security, speed and maintainability advice, ordered by "
        "priority.</p></div></div>"
    )


def _dashboard_last(last: dict[str, Any]) -> None:
    score = last["score"]
    result = last["result"]
    findings = [
        (b.get("severity", ""), f"Line {b.get('line', '?')}: {b.get('issue', '')}")
        for b in result.get("bugs", [])
    ] + [
        ("neutral", f"Line {e.get('line', '?')}: {e.get('error', '')}")
        for e in result.get("errors", [])
    ]
    if not findings:
        findings = [
            (r.get("priority", ""), r.get("title", ""))
            for r in result.get("recommendations", [])
        ]
    rows = "".join(
        f'<div class="finding">{theme.tag(level, "error" if level == "neutral" else level)}'
        f"<span>{escape(text)}</span></div>"
        for level, text in findings[:4]
    ) or '<div class="finding">No findings for this file.</div>'

    theme.html(
        '<div class="last rise">'
        '<div class="pill"><span class="eyebrow" style="color:#bfbfbf">Quality score</span>'
        f'<div class="ring" style="--score:{score or 0}" role="img" '
        f'aria-label="Score {score_text(score)}"><div>{"—" if score is None else score}'
        "</div></div>"
        f"<span>Bugs {last['bugs']} · Errors {last['errors']}</span></div>"
        '<div class="panel"><div class="eyebrow">Last prediction</div>'
        f"<h2>{escape(last['file'])}</h2>"
        f'<p class="meta">{escape(last["project"])} · {escape(last["timestamp"])} · '
        f'{escape(last["model"])}</p>'
        f"{rows}</div></div>"
    )
    if st.button("Open full result in history →"):
        state.focus_id = last["id"]
        state.hist_query = ""
        state.hist_page = 0
        st.switch_page(PAGE_HISTORY)


def _dashboard_stats(records: list[dict[str, Any]]) -> None:
    scores = [r["score"] for r in records if r["score"] is not None]
    stats = [
        ("Predictions", len(records)),
        ("Average score", round(sum(scores) / len(scores)) if scores else 0),
        ("Bugs found", sum(r["bugs"] for r in records)),
        ("Errors found", sum(r["errors"] for r in records)),
    ]
    cells = "".join(
        f'<div class="stat rise" style="--d:{i * .08}s"><span class="eyebrow">{label}</span>'
        f'<b aria-label="{value}"><span class="count" style="--to:{value}"></span></b></div>'
        for i, (label, value) in enumerate(stats)
    )
    theme.html(f'<div class="grid4" style="margin-top:3rem">{cells}</div>')

    if len(scores) > 1:
        st.markdown("#### Score trend (last 30 predictions)")
        recent = list(reversed(scores[:30]))
        st.line_chart(
            pd.DataFrame({"Score": recent}, index=range(1, len(recent) + 1)),
            color="#111111", height=240,
        )

    st.markdown("#### Recent activity")
    theme.html(
        "".join(
            f'<div class="row"><span>{escape(r["file"])}</span>'
            f'<span class="meta">{escape(r["timestamp"])}</span>'
            f'{theme.tag(theme.score_level(r["score"]), score_text(r["score"]))}</div>'
            for r in records[:5]
        )
    )


# -------------------------------------------------------------
# Analyze: upload and file selection
# -------------------------------------------------------------
def _load_zip(uploaded) -> dict[str, dict[str, str]]:
    paths = [str(p) for p in extract_zip_safely(uploaded)]
    if not paths:
        raise ValueError("No supported code files found in this ZIP.")

    root = os.path.commonpath([os.path.dirname(os.path.abspath(p)) for p in paths])
    files = {}
    for path in sorted(paths):
        name = os.path.relpath(os.path.abspath(path), root).replace("\\", "/")
        entry = {"code": "", "lang": "text", "error": ""}
        try:
            entry["code"] = read_code_file(path)
            entry["lang"] = detect_language(path)
        except (ValueError, OSError) as e:
            entry["error"] = str(e)
        files[name] = entry
    return files


def _load_single_file(uploaded) -> dict[str, dict[str, str]]:
    name = os.path.basename(uploaded.name.replace("\\", "/"))
    extension = os.path.splitext(name)[1].lower()
    if extension not in CODE_TYPES:
        raise ValueError(
            f"'{name}' is not a supported file. Upload a ZIP or one of: "
            + ", ".join(CODE_TYPES)
        )
    data = uploaded.getvalue()
    if len(data) > MAX_SINGLE_FILE_BYTES:
        raise ValueError("This file is larger than 1 MB. Upload a smaller code file.")

    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        code = data.decode("utf-16", errors="replace")
    elif b"\x00" in data:
        raise ValueError("This looks like a binary file, not source code.")
    else:
        try:
            code = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            code = data.decode("cp1252", errors="replace")
    if not code.strip():
        raise ValueError("This file is empty.")
    return {name: {"code": code, "lang": CODE_TYPES[extension], "error": ""}}


def _on_upload() -> None:
    """Runs only when the user adds, changes or removes the upload."""
    uploaded = state.get(f"zip_{state.uploader_version}")
    state.upload_error = ""
    state.results = {}
    state.selected = []
    state.project = None
    state.pop("pick", None)
    if uploaded is None:
        return

    is_zip = uploaded.name.lower().endswith(".zip")
    try:
        uploaded.seek(0)
        files = _load_zip(uploaded) if is_zip else _load_single_file(uploaded)
    except ValueError as e:
        state.upload_error = str(e)
        return
    except Exception as e:  # show any extraction problem instead of crashing
        state.upload_error = f"Could not read the upload: {e}"
        return

    state.project = {"name": uploaded.name, "is_zip": is_zip, "files": files}
    # preselect the first file that has code (not an empty __init__.py)
    state.selected = [n for n, f in files.items() if f["code"].strip()][:1]


def _remove_project() -> None:
    state.uploader_version += 1
    state.project = None
    state.results = {}
    state.selected = []
    state.upload_error = ""
    state.pop("pick", None)


def _set_selection(files: list[str]) -> None:
    state.selected = files
    state.pick = files


def _save_selection() -> None:
    state.selected = state.pick


def _save_max_files() -> None:
    state.max_files = state.max_slider


def _clear_results() -> None:
    state.results = {}


def run_analysis(names: list[str]) -> None:
    project = state.project
    progress = st.progress(0.0)
    status = st.empty()
    saved, problems = 0, 0
    total = len(names)

    for i, name in enumerate(names):
        progress.progress(i / total, text=f"{i} of {total} done")
        status.html(theme.scanner(name, f"{i + 1} of {total}"))
        entry = project["files"][name]

        if entry["error"]:
            state.results[name] = {
                "result": {"bugs": [], "errors": [], "recommendations": [],
                           "overall_score": None, "status": "skipped"},
                "notes": f"File skipped: {entry['error']}",
                "model": "n/a",
            }
            problems += 1
            continue

        try:
            result, model, notes = analyze_code_with_fallback(
                entry["code"], name, entry["lang"]
            )
        except Exception as e:  # one bad file must not stop the whole run
            result = {"bugs": [], "errors": [], "recommendations": [],
                      "overall_score": None, "status": "failed"}
            model, notes = "none", f"Analysis failed: {e}"

        state.results[name] = {"result": result, "notes": notes, "model": model}

        if result.get("fatal"):
            progress.empty()
            status.empty()
            flash("error", notes)
            return
        if result["status"] in ("ok", "partial"):
            try:
                history.add(
                    project=project["name"], file=name, language=entry["lang"],
                    code=entry["code"], result=result, model=model, notes=notes,
                )
                saved += 1
            except history.HistoryError as e:
                flash("warning", str(e))
        else:
            problems += 1

    progress.empty()
    status.empty()
    if saved:
        flash("success", f"Analyzed {saved} file(s) and saved them to history.")
    if problems:
        flash("warning", f"{problems} file(s) were skipped or failed. See the results below.")


def analyze_page() -> None:
    theme.echo_title("Analyze", "Upload · Pick · Analyze",
                     "Upload a ZIP project or a single code file.")

    # no "type=" filter: some phones grey out code files, so we check them ourselves
    st.file_uploader(
        "Upload a ZIP or a single code file",
        key=f"zip_{state.uploader_version}", on_change=_on_upload,
        help="ZIP, or one source file such as .py, .js, .jsx, .java or .cpp",
    )
    if state.upload_error:
        st.error(md(state.upload_error))

    project = state.project
    if not project:
        if not state.upload_error:
            st.info("Upload a ZIP or a code file to get started.")
        return

    files = list(project["files"])
    info, remove = st.columns([4, 1], vertical_alignment="center")
    loaded = f"with {len(files)} code file(s)" if project["is_zip"] else "and ready"
    info.success(f"**{md(project['name'])}** loaded {loaded}.")
    remove.button("Remove upload", on_click=_remove_project, width="stretch")

    to_run = _zip_controls(files) if project["is_zip"] else _single_file_controls(project)
    if to_run:
        run_analysis(to_run)

    show_flash()
    if state.results:
        _show_results()


def _single_file_controls(project: dict[str, Any]) -> list[str]:
    name, entry = next(iter(project["files"].items()))
    with st.expander("Preview code"):
        st.code(entry["code"], language=entry["lang"], line_numbers=True, height=360)
    if st.button("Analyze file", type="primary", width="stretch"):
        return [name]
    return []


def _zip_controls(files: list[str]) -> list[str]:
    with st.expander(f"Detected files ({len(files)})"):
        st.text("\n".join(files))

    state.selected = [f for f in state.selected if f in files]
    if "pick" not in state:
        state.pick = state.selected
    st.multiselect("Select file(s) to analyze", files, key="pick", on_change=_save_selection)

    b1, b2, slider = st.columns([1, 1, 3], vertical_alignment="center")
    b1.button("Select all", on_click=_set_selection, args=(files,), width="stretch")
    b2.button("Select none", on_click=_set_selection, args=([],), width="stretch")
    if "max_slider" not in state:
        state.max_slider = state.max_files
    slider.slider("Max files for bulk analyze", 1, 30, key="max_slider",
                  on_change=_save_max_files)

    chosen = list(state.pick)
    limit = min(len(files), state.max_slider)
    a1, a2 = st.columns(2)
    run_selected = a1.button(
        f"Analyze selected ({len(chosen)})", type="primary",
        disabled=not chosen, width="stretch",
    )
    run_first = a2.button(f"Analyze first {limit}", width="stretch")

    if run_selected:
        return chosen
    return files[:limit] if run_first else []


def _show_results() -> None:
    results = state.results
    st.divider()
    st.header("Results")

    rows = [
        {
            "File": name,
            "Score": info["result"].get("overall_score"),
            "Status": info["result"].get("status", "ok"),
            "Bugs": len(info["result"].get("bugs", [])),
            "Errors": len(info["result"].get("errors", [])),
            "Recommendations": len(info["result"].get("recommendations", [])),
        }
        for name, info in results.items()
    ]
    df = pd.DataFrame(rows)
    df["Score"] = df["Score"].astype("Int64")
    st.dataframe(df.sort_values("Score"), width="stretch", hide_index=True,
                 placeholder="N/A")

    scored = df["Score"].dropna()
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Files", len(df))
    m2.metric("Total bugs", int(df["Bugs"].sum()))
    m3.metric("Total errors", int(df["Errors"].sum()))
    m4.metric("Average score", score_text(round(scored.mean()) if len(scored) else None))

    stamp = history.now().strftime("%Y%m%d_%H%M%S")
    d1, d2, d3 = st.columns(3)
    d1.download_button(
        "Download JSON report",
        data=json.dumps({k: v["result"] for k, v in results.items()}, indent=2),
        file_name=f"code_review_{stamp}.json", mime="application/json",
        on_click="ignore", width="stretch",
    )
    d2.download_button(
        "Download Markdown report", data=build_markdown_report(results),
        file_name=f"code_review_{stamp}.md", mime="text/markdown",
        on_click="ignore", width="stretch",
    )
    d3.button("Clear results", on_click=_clear_results, width="stretch",
              help="Clears this screen only. History is kept.")

    st.header("Detailed analysis")
    for name, info in results.items():
        result = info["result"]
        score = result.get("overall_score")
        with st.container(border=True):
            st.markdown(f"### {md(name)}")
            theme.html(
                theme.tag(theme.score_level(score), f"Score {score_text(score)}")
            )
            if score is not None:
                st.progress(score / 100)
            if info.get("notes"):
                st.caption(md(info["notes"]))
            render_findings(result)
            with st.expander("View raw JSON"):
                st.json(result)


# -------------------------------------------------------------
# History
# -------------------------------------------------------------
def _toggle_record(record_id: str) -> None:
    if state[f"sel_{record_id}"]:
        state.hist_selected.add(record_id)
    else:
        state.hist_selected.discard(record_id)


def _select_records(ids: list[str], value: bool) -> None:
    for record_id in ids:
        state[f"sel_{record_id}"] = value
        _toggle_record(record_id)


def _search_changed() -> None:
    state.hist_query = state.search_box
    state.hist_page = 0
    state.focus_id = None


def _go_page(step: int) -> None:
    state.hist_page += step
    state.focus_id = None


@st.dialog("Confirm delete")
def confirm_delete(ids: list[str] | None, label: str) -> None:
    """ids=None means delete everything."""
    st.write(f"Delete {label}? This cannot be undone.")
    yes, no = st.columns(2)
    if yes.button("Delete", type="primary", width="stretch"):
        try:
            if ids is None:
                count = len(history.load())
                history.clear()
                state.hist_selected = set()
            else:
                count = history.delete(ids)
                state.hist_selected -= set(ids)
            flash("success", f"Deleted {count} record(s).")
        except history.HistoryError as e:
            flash("error", str(e))
        st.rerun()
    if no.button("Cancel", width="stretch"):
        st.rerun()


def history_page() -> None:
    theme.echo_title("History", f"Saved in {history.storage_label()}",
                     "Every prediction, with the code that was analyzed.")
    show_flash()

    records = load_history()
    if records is None:
        st.button("Try again")
        return
    if not records:
        theme.html('<div class="panel center rise"><h2>No history yet</h2>'
                   '<p class="meta">Analyze a file and it will be saved here.</p></div>')
        if st.button("Go to Analyze →", type="primary"):
            st.switch_page(PAGE_ANALYZE)
        return

    state.hist_selected &= {r["id"] for r in records}

    if "search_box" not in state:
        state.search_box = state.hist_query
    st.text_input("Search by file or project name", key="search_box",
                  on_change=_search_changed, placeholder="Type and press Enter")
    query = state.hist_query.strip().lower()
    shown = [r for r in records
             if query in r["file"].lower() or query in r["project"].lower()]

    pages = max(1, (len(shown) + PAGE_SIZE - 1) // PAGE_SIZE)
    state.hist_page = min(max(state.hist_page, 0), pages - 1)
    start = state.hist_page * PAGE_SIZE
    visible = shown[start:start + PAGE_SIZE]
    visible_ids = [r["id"] for r in visible]

    c1, c2, c3 = st.columns(3)
    c1.button("Select this page", on_click=_select_records, args=(visible_ids, True),
              width="stretch", disabled=not visible)
    c2.button("Unselect all", on_click=_select_records,
              args=(list(state.hist_selected), False),
              width="stretch", disabled=not state.hist_selected)
    count = len(state.hist_selected)
    if c3.button(f"Delete selected ({count})", type="primary",
                 disabled=not count, width="stretch"):
        confirm_delete(list(state.hist_selected), f"{count} selected record(s)")

    st.caption(f"Showing {len(visible)} of {len(shown)} matching · {len(records)} saved")
    if not shown:
        st.info("No records match your search.")

    for r in visible:
        _history_row(r)

    if pages > 1:
        p1, p2, p3 = st.columns([1, 2, 1], vertical_alignment="center")
        p1.button("← Newer", on_click=_go_page, args=(-1,),
                  disabled=state.hist_page == 0, width="stretch")
        p2.markdown(f"<div style='text-align:center'>Page {state.hist_page + 1} of "
                    f"{pages}</div>", unsafe_allow_html=True)
        p3.button("Older →", on_click=_go_page, args=(1,),
                  disabled=state.hist_page == pages - 1, width="stretch")

    st.divider()
    e1, e2 = st.columns(2)
    try:
        csv_data = history.raw_csv()
    except history.HistoryError as e:
        st.error(str(e))
        csv_data = b""
    e1.download_button("Download history CSV", data=csv_data, disabled=not csv_data,
                       file_name="history.csv", mime="text/csv",
                       on_click="ignore", width="stretch")
    if e2.button("Delete all history", width="stretch"):
        confirm_delete(None, f"all {len(records)} record(s)")


def _history_row(r: dict[str, Any]) -> None:
    rid = r["id"]
    row = st.container(key=f"row_{rid}")   # CSS keeps checkbox and card side by side
    box, body = row.columns([0.04, 0.96], vertical_alignment="top")
    key = f"sel_{rid}"
    if key not in state:
        state[key] = rid in state.hist_selected
    box.checkbox(f"Select {r['file']}", key=key, label_visibility="collapsed",
                 on_change=_toggle_record, args=(rid,))

    label = (f"**{md(r['file'])}** · Score {score_text(r['score'])} · Bugs {r['bugs']} · "
             f"Errors {r['errors']} · {md(r['timestamp'])}")
    with body.expander(label, expanded=rid == state.focus_id):
        st.caption(
            md(f"Project: {r['project']} · Model: {r['model']} · Status: {r['status']}"
               + (f" · {r['notes']}" if r["notes"] else ""))
        )
        view = st.segmented_control(
            "View", ["Findings", "Code", "JSON"], default="Findings",
            key=f"view_{rid}", label_visibility="collapsed",
        )
        if view == "Code":
            st.code(r["code"], language=r["language"], line_numbers=True, height=420)
        elif view == "JSON":
            st.json(r["result"])
        else:
            render_findings(r["result"])
        d1, d2 = st.columns(2)
        d1.download_button(
            "Download this result", data=json.dumps(r["result"], indent=2),
            file_name=f"review_{rid}.json", mime="application/json",
            key=f"dl_{rid}", on_click="ignore", width="stretch",
        )
        if d2.button("Delete this record", key=f"del_{rid}", width="stretch"):
            confirm_delete([rid], f"the record for {md(r['file'])}")


# -------------------------------------------------------------
# Navigation
# -------------------------------------------------------------
PAGE_DASHBOARD = st.Page(dashboard_page, title="Dashboard", default=True)
PAGE_ANALYZE = st.Page(analyze_page, title="Analyze", url_path="analyze")
PAGE_HISTORY = st.Page(history_page, title="History", url_path="history")
PAGES = [PAGE_DASHBOARD, PAGE_ANALYZE, PAGE_HISTORY]

current = st.navigation(PAGES, position="hidden")
# our own top bar, so the links stay visible on phones too
with st.container(key="nav", horizontal=True):
    for i, page in enumerate(PAGES):
        with st.container(key=f"navon_{i}" if page.title == current.title else f"navoff_{i}",
                          width="content"):
            st.page_link(page, label=page.title)
current.run()
theme.footer(history.storage_label())
