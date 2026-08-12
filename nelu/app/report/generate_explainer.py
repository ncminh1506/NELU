"""Render the plain-language ("giai thich de hieu") NeLu report.

Same underlying simulation data as app.report.generate, but written for a
non-technical audience: a 7-step story of the pipeline, one concrete SOS
case traced end-to-end with real numbers, and a plain-language glossary.
No feature/model jargon is assumed; every technical term used is defined
inline the first time it appears.
"""

from __future__ import annotations

import base64
import json
from datetime import datetime
from pathlib import Path

from app.report.charts import render_all_charts

PROJECT_ROOT = Path(__file__).resolve().parents[2]
EXPERIMENTS_DIR = PROJECT_ROOT / "experiments"
CHARTS_DIR = EXPERIMENTS_DIR / "charts"
OUTPUT_PATH = PROJECT_ROOT.parent / "NeLu_Bao_Cao_De_Hieu.html"

SCENARIO_ORDER = ["A", "B", "C", "D"]
SCENARIO_VN = {
    "A": ("Bình thường", "Không có lũ, mạng viễn thông hoạt động tốt."),
    "B": ("Ngập đô thị", "Có lũ vừa, một số đường bị ngập, sóng điện thoại vẫn còn."),
    "C": ("Thảm họa + mất mạng", "Lũ nặng, nhiều đường bị chặn, mất sóng viễn thông."),
    "D": ("Thảm họa nghiêm trọng", "Lũ rất nặng, rất nhiều tín hiệu SOS, phần lớn điện thoại mất kết nối."),
}
PRIORITY_VN = {"CRITICAL": "Khẩn cấp nhất", "HIGH": "Rất cần giúp", "MEDIUM": "Cần hỗ trợ", "LOW": "Còn tạm ổn"}
PRIORITY_COLOR_VAR = {"CRITICAL": "var(--critical)", "HIGH": "var(--high)", "MEDIUM": "var(--medium)", "LOW": "var(--safe)"}


def _b64(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def _n(value, digits=1, unit="", vi_decimal=False):
    if value is None:
        return "không rõ"
    s = f"{value:.{digits}f}"
    if vi_decimal:
        s = s.replace(".", ",")
    return f"{s}{unit}"


def _pct(value, digits=0):
    if value is None:
        return "không rõ"
    return f"{value * 100:.{digits}f}%"


def build_overview_timeline() -> str:
    steps = [
        ("Lũ dâng lên", "Mưa lớn hoặc nước sông dâng khiến nhiều khu vực bị ngập, có nơi ngập nhẹ, có nơi ngập sâu."),
        ("Người dân gửi tín hiệu SOS", "Ai đang gặp nguy hiểm bấm nút cầu cứu trên điện thoại, kèm theo vị trí và tình trạng của mình."),
        ("Điện thoại truyền tin cho nhau", "Nếu mất sóng, điện thoại sẽ tự “chuyền tay” tín hiệu SOS qua các điện thoại gần đó cho tới khi tới nơi có thể gửi đi tiếp."),
        ("Tín hiệu về tới trung tâm chỉ huy", "Khi tín hiệu tới được một trạm thu nhận (gọi là trạm gateway), nó được đưa vào hệ thống trung tâm."),
        ("Máy tính xếp loại mức độ khẩn cấp", "Hệ thống tự động chấm điểm và xếp mỗi lời cầu cứu vào 1 trong 4 mức, để đội cứu hộ biết nên đến ai trước."),
        ("Máy tính tìm đường né chỗ ngập", "Thay vì chỉ đường ngắn nhất như bình thường, hệ thống tính lại và né những đoạn đường đang ngập nặng hoặc bị chặn."),
        ("Đội cứu hộ ra quyết định", "Con người luôn là người quyết định cuối cùng — hệ thống chỉ cung cấp dữ liệu và gợi ý để quyết định nhanh và chính xác hơn."),
    ]
    items = "\n".join(
        f'''<li class="tl-step">
          <div class="tl-marker">{i+1}</div>
          <div class="tl-body"><h4>{title}</h4><p>{desc}</p></div>
        </li>''' for i, (title, desc) in enumerate(steps)
    )
    return f'<ol class="timeline">{items}</ol>'


def build_scenario_compare_table(summary: dict) -> str:
    rows = []
    for k in SCENARIO_ORDER:
        name, _ = SCENARIO_VN[k]
        d = summary["scenarios"][k]
        rows.append(
            f'<tr><td><strong>{k}</strong> — {name}</td>'
            f'<td class="num">{d["sos"]["count"]}</td>'
            f'<td class="num">{_pct(d["roads"]["blocked_fraction"])}</td>'
            f'<td class="num">{_pct(d["mesh"]["delivery_rate"])}</td>'
            f'<td class="num">{_pct(d["sos"]["priority_counts"].get("CRITICAL",0)/d["sos"]["count"] if d["sos"]["count"] else None)}</td></tr>'
        )
    return f'''<table class="data-table"><thead><tr>
      <th>Kịch bản</th><th>Số lời SOS</th><th>Đường bị chặn</th>
      <th>Tin nhắn mesh đến nơi</th><th>Tỷ lệ Khẩn cấp nhất</th>
    </tr></thead><tbody>{"".join(rows)}</tbody></table>'''


def build_story_section(summary: dict) -> str:
    d = summary["scenarios"]["D"]
    se = d["story_example"]
    mesh = d["mesh"]
    rb, ra = se["route_before"], se["route_after"]

    who = []
    if se["elderly"]:
        who.append(f"{se['elderly']} người cao tuổi")
    if se["children"]:
        who.append(f"{se['children']} trẻ em")
    other = se["people_count"] - se["elderly"] - se["children"]
    if other > 0:
        who.append(f"{other} người lớn khác")
    who_text = ", ".join(who) if who else f"{se['people_count']} người"

    extra_time = (ra["travel_time_s"] or 0) - (rb["travel_time_s"] or 0)

    return f'''
    <div class="story-card">
      <div class="story-tag">Ví dụ thật từ mô phỏng &middot; Kịch bản D &middot; mã SOS #{se["id"]}</div>

      <div class="story-beat">
        <div class="beat-num">1</div>
        <div>
          <h4>Một lời cầu cứu xuất hiện</h4>
          <p>Hệ thống tạo ra một tín hiệu SOS mô tả: <strong>{who_text}</strong> đang ở trong vùng nước sâu
          <strong>{_n(se["water_depth_m"],2," m")}</strong> (cao hơn đầu gối rất nhiều), đã chờ được cứu suốt
          <strong>{_n(se["waiting_time_h"],1," giờ")}</strong>, pin điện thoại chỉ còn <strong>{_n(se["battery_pct"],0,"%")}</strong>,
          và <strong>hoàn toàn không có sóng viễn thông</strong> &mdash; điện thoại chỉ còn cách duy nhất là
          nhờ các điện thoại khác xung quanh chuyền tin giúp.</p>
        </div>
      </div>

      <div class="story-beat">
        <div class="beat-num">2</div>
        <div>
          <h4>Tin nhắn được chuyền tay qua mạng lưới điện thoại</h4>
          <p>Trong toàn bộ kịch bản này, một tin nhắn đến được trạm chỉ huy phải nhảy qua trung bình
          <strong>{_n(mesh["average_hops"],1)} điện thoại</strong> trung gian, và chỉ khoảng
          <strong>{_pct(mesh["delivery_rate"])}</strong> số tin gửi đi là đến nơi thành công &mdash; vì thảm họa
          càng nặng, càng nhiều điện thoại hết pin hoặc ở quá xa nhau. Đây chính là giới hạn thật của việc
          "chuyền tay" tin nhắn khi không có sóng: nó có thể cứu được một phần, nhưng không phải phép màu.</p>
        </div>
      </div>

      <div class="story-beat">
        <div class="beat-num">3</div>
        <div>
          <h4>Máy tính chấm điểm mức độ khẩn cấp</h4>
          <p>Hệ thống tính ra điểm nguy cấp <strong>{_n(se["priority_score"],2)} trên thang 0&ndash;1</strong> và
          xếp trường hợp này vào nhóm
          <strong style="color:{PRIORITY_COLOR_VAR[se["priority_class"]]}">{PRIORITY_VN[se["priority_class"]]}</strong>.
          Lý do: có người cao tuổi, nước đã ngập rất sâu, thời gian chờ đã gần 4 tiếng, và không còn liên lạc
          được &mdash; đúng như một y tá trực cấp cứu sẽ ưu tiên bệnh nhân nguy hiểm nhất trước, bất kể ai đến trước.</p>
        </div>
      </div>

      <div class="story-beat">
        <div class="beat-num">4</div>
        <div>
          <h4>Tìm đường đến nơi an toàn nhất</h4>
          <p>Trạm cứu hộ gần nhất cách đó <strong>{_n(se["distance_to_rescue_m"]/1000,2," km")}</strong>. Theo bản đồ
          bình thường, đường ngắn nhất dài {_n(rb["length_m"],0," m")}, mất khoảng {_n((rb["travel_time_s"] or 0)/60,1," phút")}.
          Nhưng đường đó đi qua vùng đang ngập nặng. Sau khi tính lại theo tình trạng ngập thật,
          hệ thống chọn một đường khác dài {_n(ra["length_m"],0," m")}, né được
          <strong>{ra["blocked_edges"]} đoạn đường bị chặn</strong>, chỉ tốn thêm khoảng
          <strong>{_n(extra_time/60,1," phút")}</strong> &mdash; một sự đánh đổi nhỏ để tránh xe cứu hộ bị mắc kẹt
          giữa dòng nước.</p>
        </div>
      </div>

      <div class="story-beat">
        <div class="beat-num">5</div>
        <div>
          <h4>Con người ra quyết định</h4>
          <p>Đội cứu hộ nhận được đầy đủ thông tin trên một màn hình duy nhất: mức độ khẩn cấp, vị trí, và
          đường đi an toàn nhất. Hệ thống không tự ý điều xe &mdash; nó chỉ giúp người ra quyết định nhanh hơn
          và chính xác hơn trong lúc mọi thứ đều hỗn loạn.</p>
        </div>
      </div>
    </div>
    '''


CSS = """
:root {
  --bg: #f7f5f2;
  --surface: #ffffff;
  --surface-alt: #efeae2;
  --ink: #211a12;
  --ink-dim: #6b6255;
  --border: #e3dbcd;
  --accent: #4338ca;
  --accent-strong: #3730a3;
  --accent-soft: #e6e4fb;
  --critical: #dc2626;
  --high: #ea580c;
  --medium: #ca8a04;
  --safe: #16a34a;
  --water: #2563eb;
  --shadow: 0 1px 2px rgba(33,26,18,0.06), 0 10px 28px rgba(33,26,18,0.07);
}

@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #171313;
    --surface: #211c1a;
    --surface-alt: #2a2422;
    --ink: #f1ece3;
    --ink-dim: #b3a999;
    --border: #3a332e;
    --accent: #a5b4fc;
    --accent-strong: #c7d2fe;
    --accent-soft: #2d2a4a;
    --critical: #f87171;
    --high: #fb923c;
    --medium: #facc15;
    --safe: #4ade80;
    --water: #60a5fa;
    --shadow: 0 1px 2px rgba(0,0,0,0.35), 0 10px 28px rgba(0,0,0,0.4);
  }
}
:root[data-theme="dark"] {
  --bg: #171313; --surface: #211c1a; --surface-alt: #2a2422;
  --ink: #f1ece3; --ink-dim: #b3a999; --border: #3a332e;
  --accent: #a5b4fc; --accent-strong: #c7d2fe; --accent-soft: #2d2a4a;
  --critical: #f87171; --high: #fb923c; --medium: #facc15; --safe: #4ade80; --water: #60a5fa;
  --shadow: 0 1px 2px rgba(0,0,0,0.35), 0 10px 28px rgba(0,0,0,0.4);
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0; background: var(--bg); color: var(--ink);
  font-family: Georgia, "Iowan Old Style", "Noto Serif", "Times New Roman", serif;
  font-size: 17.5px; line-height: 1.7;
}
h1, h2, h3, h4 {
  font-family: -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  font-weight: 800; color: var(--ink); text-wrap: balance; margin: 0 0 0.45em 0;
  letter-spacing: -0.01em;
}
.mono { font-family: ui-monospace, "Cascadia Code", Consolas, monospace; font-variant-numeric: tabular-nums; }
a { color: var(--accent-strong); }
strong { color: var(--ink); }

.topbar {
  position: sticky; top: 0; z-index: 10; display: flex; align-items: center; gap: 1.4rem;
  padding: 0.7rem 1.6rem; background: color-mix(in srgb, var(--surface) 90%, transparent);
  backdrop-filter: blur(6px); border-bottom: 1px solid var(--border); overflow-x: auto;
}
.topbar .brand { font-family: -apple-system, sans-serif; font-weight: 800; font-size: 1rem; white-space: nowrap; }
.topbar nav { display: flex; gap: 1rem; font-size: 0.82rem; white-space: nowrap; }
.topbar nav a { color: var(--ink-dim); text-decoration: none; font-family: -apple-system, sans-serif; }
.topbar nav a:hover { color: var(--accent-strong); }

header.hero { max-width: 760px; margin: 0 auto; padding: 3.4rem 1.6rem 2rem; }
.eyebrow {
  display: inline-block; text-transform: uppercase; letter-spacing: 0.13em; font-size: 0.7rem;
  font-family: -apple-system, sans-serif; font-weight: 800; color: var(--accent-strong);
  background: var(--accent-soft); border-radius: 3px; padding: 0.3rem 0.65rem; margin-bottom: 1.1rem;
}
header.hero h1 { font-size: 2.5rem; line-height: 1.15; max-width: 16ch; }
header.hero p.lede { font-family: Georgia, serif; font-size: 1.18rem; color: var(--ink-dim); margin-top: 1rem; max-width: 62ch; }
.hero-note {
  margin-top: 1.6rem; font-family: -apple-system, sans-serif; font-size: 0.92rem;
  background: var(--surface); border: 1px solid var(--border); border-left: 4px solid var(--accent);
  border-radius: 5px; padding: 0.9rem 1.1rem; color: var(--ink);
}

main { max-width: 760px; margin: 0 auto; padding: 0 1.6rem 4rem; }
main.wide { max-width: 1080px; }

section.report-section { margin: 3.6rem 0; }
.section-head { margin-bottom: 1.3rem; }
.section-head .eyebrow2 {
  font-family: -apple-system, sans-serif; font-weight: 800; font-size: 0.78rem;
  text-transform: uppercase; letter-spacing: 0.08em; color: var(--accent-strong);
}
.section-head h2 { font-size: 1.7rem; margin-top: 0.3rem; }
p.dim { color: var(--ink-dim); }

.timeline { list-style: none; margin: 1.6rem 0 0; padding: 0; position: relative; }
.timeline::before {
  content: ""; position: absolute; left: 1.05rem; top: 0.4rem; bottom: 0.4rem; width: 2px;
  background: var(--border);
}
.tl-step { position: relative; display: flex; gap: 1.1rem; padding: 0 0 1.9rem 0; }
.tl-step:last-child { padding-bottom: 0; }
.tl-marker {
  flex: none; width: 2.15rem; height: 2.15rem; border-radius: 50%;
  background: var(--accent); color: white; display: flex; align-items: center; justify-content: center;
  font-family: -apple-system, sans-serif; font-weight: 800; font-size: 0.95rem;
  box-shadow: var(--shadow); z-index: 1;
}
.tl-body h4 { font-size: 1.06rem; margin-bottom: 0.25rem; }
.tl-body p { margin: 0; color: var(--ink-dim); font-size: 0.98rem; }

.analogy {
  background: var(--surface); border: 1px solid var(--border); border-radius: 8px;
  padding: 1.3rem 1.5rem; margin: 1.4rem 0; box-shadow: var(--shadow);
}
.analogy .tag {
  font-family: -apple-system, sans-serif; font-weight: 800; font-size: 0.72rem; text-transform: uppercase;
  letter-spacing: 0.08em; color: var(--accent-strong); display: block; margin-bottom: 0.5rem;
}

.fact-strip {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(150px,1fr)); gap: 1px;
  background: var(--border); border: 1px solid var(--border); border-radius: 6px; overflow: hidden;
  margin: 1.2rem 0; font-family: -apple-system, sans-serif;
}
.fact-strip .fact { background: var(--surface); padding: 0.9rem 1rem; }
.fact-strip .fact .v { font-size: 1.35rem; font-weight: 800; }
.fact-strip .fact .l { font-size: 0.72rem; color: var(--ink-dim); text-transform: uppercase; letter-spacing: 0.04em; }

.story-card {
  background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
  padding: 1.8rem; margin-top: 1.4rem; box-shadow: var(--shadow);
}
.story-tag {
  font-family: ui-monospace, monospace; font-size: 0.76rem; color: var(--accent-strong);
  background: var(--accent-soft); display: inline-block; padding: 0.2rem 0.6rem; border-radius: 4px;
  margin-bottom: 1.2rem;
}
.story-beat { display: flex; gap: 1rem; padding: 1rem 0; border-top: 1px dashed var(--border); }
.story-beat:first-of-type { border-top: none; padding-top: 0; }
.beat-num {
  flex: none; width: 1.9rem; height: 1.9rem; border-radius: 50%; background: var(--accent-soft);
  color: var(--accent-strong); font-family: -apple-system, sans-serif; font-weight: 800; font-size: 0.9rem;
  display: flex; align-items: center; justify-content: center;
}
.story-beat h4 { font-family: -apple-system, sans-serif; font-size: 1.02rem; margin-bottom: 0.3rem; }
.story-beat p { margin: 0; }

.map-figure { margin: 1.5rem 0; }
.map-figure img { width: 100%; height: auto; border-radius: 8px; border: 1px solid var(--border); box-shadow: var(--shadow); }
.map-figure figcaption { font-family: -apple-system, sans-serif; font-size: 0.82rem; color: var(--ink-dim); margin-top: 0.5rem; }

.chart-grid { display: grid; grid-template-columns: 1fr; gap: 1.4rem; margin-top: 1.3rem; }
.chart-grid.two { grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); }
.chart-card { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 1rem; box-shadow: var(--shadow); }
.chart-card img { width: 100%; height: auto; display: block; border-radius: 4px; }
.chart-card .cap { font-family: -apple-system, sans-serif; font-size: 0.85rem; color: var(--ink-dim); margin-top: 0.7rem; }

table.data-table { width: 100%; border-collapse: collapse; font-family: -apple-system, sans-serif; font-size: 0.9rem; background: var(--surface); }
table.data-table th, table.data-table td { padding: 0.55rem 0.6rem; border-bottom: 1px solid var(--border); text-align: left; }
table.data-table th { font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--ink-dim); border-bottom: 2px solid var(--border); }
td.num, th.num { text-align: right; font-family: ui-monospace, monospace; font-variant-numeric: tabular-nums; }
.table-scroll { overflow-x: auto; }

.honesty-box {
  background: var(--accent-soft); border: 1px solid var(--accent); border-radius: 8px;
  padding: 1.4rem 1.6rem; margin: 1.4rem 0; font-family: -apple-system, sans-serif; font-size: 0.96rem;
}
.honesty-box h3 { font-size: 1.05rem; color: var(--accent-strong); }
.honesty-box ul { padding-left: 1.2rem; margin: 0.6rem 0 0; }
.honesty-box li { margin-bottom: 0.5rem; }

dl.glossary { display: grid; grid-template-columns: 1fr; gap: 1.1rem; margin-top: 1.2rem; }
dl.glossary dt { font-family: -apple-system, sans-serif; font-weight: 800; font-size: 1rem; }
dl.glossary dd { margin: 0.25rem 0 0; color: var(--ink-dim); }

footer {
  border-top: 1px solid var(--border); padding: 2rem 1.6rem; text-align: center;
  font-family: -apple-system, sans-serif; font-size: 0.8rem; color: var(--ink-dim);
}

@media (max-width: 640px) {
  header.hero { padding: 2.4rem 1.1rem 1.5rem; }
  header.hero h1 { font-size: 1.9rem; }
  main { padding: 0 1.1rem 3rem; }
  body { font-size: 16.5px; }
}
"""


def generate_explainer_report() -> Path:
    with open(EXPERIMENTS_DIR / "summary.json", "r", encoding="utf-8") as handle:
        summary = json.load(handle)

    charts = render_all_charts(summary, CHARTS_DIR)
    chart_b64 = {name: _b64(path) for name, path in charts.items()}
    map_d = _b64(PROJECT_ROOT / summary["scenarios"]["D"]["artifacts"]["map_png"].replace("\\", "/"))

    total_sos = sum(summary["scenarios"][k]["sos"]["count"] for k in SCENARIO_ORDER)
    pdr_a = summary["scenarios"]["A"]["mesh"]["delivery_rate"]
    pdr_d = summary["scenarios"]["D"]["mesh"]["delivery_rate"]

    body = f'''
<div class="topbar">
  <span class="brand">NeLu &middot; Giải thích dễ hiểu</span>
  <nav>
    <a href="#van-de">Vấn đề</a>
    <a href="#toan-canh">Toàn cảnh</a>
    <a href="#chi-tiet">7 bước</a>
    <a href="#cau-chuyen">Một câu chuyện</a>
    <a href="#so-sanh">So sánh</a>
    <a href="#that-hay-gia">Thật hay mô phỏng?</a>
    <a href="#tu-dien">Từ điển</a>
  </nav>
</div>

<header class="hero">
  <span class="eyebrow">Giải thích dễ hiểu &middot; Không cần kiến thức chuyên môn</span>
  <h1>NeLu hoạt động như thế nào?</h1>
  <p class="lede">
    NeLu là một phần mềm thử nghiệm giúp trả lời ba câu hỏi khó nhất khi lũ lụt xảy ra:
    ai đang gặp nguy hiểm, ai cần được cứu trước, và đường nào để đến được chỗ họ &mdash;
    ngay cả khi mất điện và mất sóng điện thoại. Bài viết này giải thích từng bước NeLu
    làm việc đó như thế nào, bằng ví dụ đời thường và số liệu thật lấy từ một lần chạy thử.
  </p>
  <div class="hero-note">
    Lưu ý quan trọng: đây là <strong>báo cáo về một bản mô phỏng nghiên cứu</strong> chạy trên máy tính,
    không phải một hệ thống đang hoạt động ngoài đời thật. Toàn bộ bản đồ, cơn lũ, và lời cầu cứu
    trong báo cáo này đều do máy tính tự tạo ra để thử nghiệm ý tưởng &mdash; xem mục
    "<a href="#that-hay-gia">Thật hay mô phỏng?</a>" để biết rõ ranh giới này.
  </div>
</header>

<main>

  <section class="report-section" id="van-de">
    <div class="section-head"><span class="eyebrow2">Vì sao NeLu ra đời</span><h2>Khi lũ đến, cứu hộ khó ở đâu?</h2></div>
    <p>Việt Nam, đặc biệt miền Trung và các đô thị lớn như Đà Nẵng, Hà Nội, TP.HCM, thường xuyên đối mặt
    với lũ lụt bất ngờ. Khi lũ lớn xảy ra, ba điều thường xảy ra cùng lúc: <strong>mất điện</strong>,
    <strong>cột sóng điện thoại quá tải hoặc bị hỏng</strong>, và <strong>nhiều tuyến đường bị ngập không
    thể đi qua</strong>. Lúc đó, đội cứu hộ phải trả lời ba câu hỏi cực kỳ khó trong điều kiện gần như
    "mù thông tin":</p>
    <div class="fact-strip">
      <div class="fact"><div class="v">1</div><div class="l">Ai đang gặp nguy hiểm?</div></div>
      <div class="fact"><div class="v">2</div><div class="l">Ai cần cứu trước tiên?</div></div>
      <div class="fact"><div class="v">3</div><div class="l">Đi đường nào để đến nơi?</div></div>
    </div>
    <p>NeLu là một dự án nghiên cứu thử trả lời ba câu hỏi đó bằng công nghệ: bản đồ số, mạng lưới điện
    thoại tự truyền tin khi mất sóng, và trí tuệ nhân tạo hỗ trợ xếp loại mức độ khẩn cấp.</p>
  </section>

  <section class="report-section" id="toan-canh">
    <div class="section-head"><span class="eyebrow2">Bức tranh toàn cảnh</span><h2>7 bước, từ lúc lũ dâng đến lúc được cứu</h2></div>
    <p class="dim">Đây là toàn bộ hành trình mà NeLu mô phỏng, tóm tắt trong 7 bước. Phần dưới sẽ đi sâu vào từng bước.</p>
    {build_overview_timeline()}
  </section>

  <section class="report-section" id="chi-tiet">
    <div class="section-head"><span class="eyebrow2">Đi sâu từng bước</span><h2>Bên trong mỗi bước, điều gì thực sự xảy ra?</h2></div>

    <h3>Bước 1 &amp; 2 &mdash; Một "thành phố ảo" và cơn lũ ảo để thử nghiệm</h3>
    <p>NeLu chưa dùng bản đồ thật của một thành phố cụ thể. Thay vào đó, nó tự "vẽ" ra một thành phố
    giả định: có đường sá, một con sông, vài bệnh viện và trạm cứu hộ &mdash; đủ giống thật để thử
    nghiệm các ý tưởng một cách an toàn, trước khi áp dụng vào dữ liệu thật. Sau đó, nó giả lập một
    cơn lũ: nước "dâng" từ phía bờ sông, lan dần vào các khu dân cư, cộng thêm vài điểm mưa to cục bộ
    &mdash; giống như đổ nước từ một cái ly ra một mặt bàn nghiêng và xem nước lan tới đâu.</p>
    <div class="analogy">
      <span class="tag">Ví như</span>
      Một trò chơi mô phỏng thành phố (kiểu SimCity), nhưng thay vì xây nhà, NeLu dùng nó để luyện tập
      xử lý thảm họa trước khi phải làm điều đó với thành phố thật.
    </div>

    <h3>Bước 2 (tiếp) &mdash; Bốn mức độ lũ được thử nghiệm</h3>
    <p>Để xem hệ thống hoạt động ra sao khi tình huống ngày càng xấu đi, NeLu thử lần lượt 4 kịch bản,
    từ nhẹ đến rất nặng:</p>
    {build_scenario_compare_table(summary)}

    <h3>Bước 3 &mdash; Một lời cầu cứu (SOS) chứa những gì?</h3>
    <p>Khi một người bấm nút cầu cứu, điện thoại của họ gửi đi một gói thông tin nhỏ, gồm: vị trí, có
    bao nhiêu người, trong đó có trẻ em hay người già không, nước đã ngập sâu bao nhiêu, họ đã chờ bao
    lâu, pin điện thoại còn bao nhiêu phần trăm, và có sóng điện thoại hay không. Mỗi thông tin này đều
    quan trọng: ví dụ pin sắp hết nghĩa là họ có thể sắp "biến mất" khỏi hệ thống liên lạc, còn nước
    ngập sâu và có trẻ nhỏ là dấu hiệu nguy hiểm cao.</p>

    <h3>Bước 4 &mdash; Khi hết sóng: mạng lưới điện thoại "rỉ tai" nhau</h3>
    <div class="analogy">
      <span class="tag">Ví như</span>
      Trò chơi "rỉ tai" (truyền tin) hồi nhỏ: bạn A không thể hét đủ to để người quản trò ở cuối lớp
      nghe thấy, nên bạn A nói nhỏ với bạn B ngồi gần, B lại truyền tiếp cho C, cứ thế cho tới khi có ai
      đó đủ gần để tin đến được đích.
    </div>
    <p>Với NeLu, mỗi điện thoại đóng vai trò như một "trạm chuyền tin": nếu không gửi được tín hiệu
    thẳng tới trung tâm chỉ huy, nó sẽ phát tín hiệu ra xung quanh; điện thoại khác nghe được sẽ phát
    tiếp, cho tới khi tín hiệu tới được một trạm thu nhận (gateway) &mdash; ví dụ đặt tại các trạm cứu
    hộ. Để tránh tín hiệu "vang vọng" mãi không dừng, hệ thống có hai luật đơn giản: mỗi tín hiệu chỉ
    được phép "nhảy" qua tối đa 12 điện thoại (giống như một tấm vé xe buýt chỉ có 12 lượt), và mỗi điện
    thoại chỉ phát lại một tín hiệu đúng một lần (nếu đã nghe rồi thì không hét lại).</p>
    <p>Đây cũng là bước có nhiều giới hạn thực tế nhất: nếu điện thoại quá thưa hoặc quá xa nhau, tín
    hiệu có thể không bao giờ tới nơi. Số liệu thật ở mục "Một câu chuyện" bên dưới minh họa rõ điều này.</p>

    <h3>Bước 5 &mdash; Máy tính xếp loại "ai cần cứu gấp nhất"</h3>
    <div class="analogy">
      <span class="tag">Ví như</span>
      Một y tá trực phòng cấp cứu: không khám theo thứ tự ai đến trước, mà ưu tiên người nguy hiểm đến
      tính mạng nhất trước tiên.
    </div>
    <p>NeLu tính một "điểm nguy cấp" từ 0 đến 1 cho mỗi lời cầu cứu, dựa trên: nước ngập sâu bao nhiêu,
    có trẻ em/người già không, đã chờ bao lâu, pin sắp hết chưa, và có bị mất liên lạc hoàn toàn không.
    Điểm càng cao thì được xếp vào nhóm càng khẩn cấp: <strong style="color:var(--critical)">Khẩn cấp nhất</strong>,
    <strong style="color:var(--high)">Rất cần giúp</strong>, <strong style="color:var(--medium)">Cần hỗ trợ</strong>,
    hoặc <strong style="color:var(--safe)">Còn tạm ổn</strong>. Ngoài công thức chấm điểm rõ ràng này (mà con
    người có thể kiểm tra lại bất cứ lúc nào), nhóm nghiên cứu còn thử xem một mô hình học máy có thể tự học
    theo cách chấm điểm đó hay không &mdash; nhưng chỉ để so sánh, <strong>không dùng để tự ra quyết định</strong>.
    Máy không bao giờ tự chọn ai được cứu; nó chỉ đưa ra gợi ý ưu tiên cho con người.</p>

    <h3>Bước 6 &mdash; "Google Maps mùa lũ"</h3>
    <div class="analogy">
      <span class="tag">Ví như</span>
      GPS thông thường luôn chỉ đường ngắn nhất, kể cả khi đường đó đang ngập sâu &mdash; vì nó không
      biết. NeLu thì biết, và tự động tính lại.
    </div>
    <p>NeLu tính lại "giá" phải trả để đi qua mỗi đoạn đường: đường khô thì giá bình thường, đường ngập
    nhẹ thì giá nhích lên một chút, ngập vừa thì giá tăng mạnh, và ngập quá sâu (trên nửa mét) thì coi
    như "đường cấm", không cho đi qua nữa. Sau đó, hệ thống tự tìm con đường có tổng "giá" thấp nhất
    từ vị trí người gặp nạn đến trạm cứu hộ gần nhất &mdash; đó chính là con đường né được nhiều chỗ ngập
    nhất trong khi vẫn nhanh nhất có thể.</p>

    <h3>Bước 7 &mdash; Con người luôn là người quyết định cuối cùng</h3>
    <p>NeLu tổng hợp tất cả kết quả trên &mdash; mức độ khẩn cấp, vị trí, đường đi an toàn &mdash; thành
    thông tin dễ nhìn cho đội cứu hộ. Nhưng quyết định điều xe, điều người, luôn thuộc về con người.
    NeLu chỉ giúp con người quyết định nhanh hơn và có căn cứ hơn giữa lúc mọi thứ hỗn loạn.</p>
  </section>

  <section class="report-section" id="cau-chuyen">
    <div class="section-head"><span class="eyebrow2">Từ lý thuyết đến thực tế</span><h2>Theo dõi một trường hợp cụ thể, từng bước</h2></div>
    <p class="dim">Đây không phải là một câu chuyện tưởng tượng &mdash; toàn bộ số liệu dưới đây được lấy
    trực tiếp từ một lần chạy thử kịch bản "Thảm họa nghiêm trọng" (Scenario D), trường hợp có mức khẩn
    cấp cao nhất trong số các tín hiệu mesh mà hệ thống ghi nhận được.</p>
    {build_story_section(summary)}
    <figure class="map-figure">
      <img src="{map_d}" alt="Bản đồ minh họa kịch bản D với vùng ngập, các lời cầu cứu và tuyến đường né lũ" loading="lazy" />
      <figcaption>Bản đồ khu vực trong kịch bản này: nền xanh dương càng đậm là nước càng sâu; các chấm tròn
      là những lời cầu cứu khác, màu theo mức độ khẩn cấp (đỏ = khẩn cấp nhất, cam = rất cần giúp, vàng = cần
      hỗ trợ, xanh lá = còn tạm ổn); đường màu tím là tuyến đường né lũ mà hệ thống đề xuất.</figcaption>
    </figure>
  </section>

  <section class="report-section wide" id="so-sanh">
    <div class="section-head"><span class="eyebrow2">Nhìn toàn cảnh</span><h2>So sánh 4 kịch bản, từ nhẹ đến nặng</h2></div>
    <p class="dim">Bốn biểu đồ dưới đây cho thấy điều gì thay đổi khi thảm họa ngày càng nghiêm trọng hơn.</p>
    <div class="chart-grid two">
      <div class="chart-card">
        <img src="{chart_b64['flood']}" alt="Biểu đồ độ sâu nước trung bình và tỷ lệ đường bị chặn qua các kịch bản" />
        <p class="cap">Khi kịch bản nặng hơn, nước dâng cao hơn và càng nhiều đoạn đường bị chặn hoàn toàn.</p>
      </div>
      <div class="chart-card">
        <img src="{chart_b64['mesh']}" alt="Biểu đồ tỷ lệ tin nhắn mesh đến nơi và khả năng vươn tới trạm chỉ huy" />
        <p class="cap">Mạng lưới "rỉ tai" hoạt động tốt nhất khi ít người cần dùng đến nó (kịch bản A), và
        khó khăn hơn hẳn khi cả thành phố đều mất sóng cùng lúc (kịch bản D).</p>
      </div>
      <div class="chart-card">
        <img src="{chart_b64['routing']}" alt="Biểu đồ thời gian di chuyển trước và sau khi né lũ" />
        <p class="cap">Đường né lũ (màu tím) thường mất thêm vài phút so với đường ngắn nhất thông thường
        (màu xám) &mdash; một sự đánh đổi nhỏ để tránh xe cứu hộ mắc kẹt.</p>
      </div>
      <div class="chart-card">
        <img src="{chart_b64['priority']}" alt="Biểu đồ phân bố mức độ khẩn cấp của các lời cầu cứu qua từng kịch bản" />
        <p class="cap">Càng về kịch bản nặng, càng nhiều lời cầu cứu rơi vào nhóm "Khẩn cấp nhất" và
        "Rất cần giúp" (đỏ và cam).</p>
      </div>
    </div>
  </section>

  <section class="report-section" id="that-hay-gia">
    <div class="section-head"><span class="eyebrow2">Rất quan trọng</span><h2>Đây có phải hệ thống thật đang hoạt động không?</h2></div>
    <div class="honesty-box">
      <h3>Không. Đây là một bản mô phỏng nghiên cứu.</h3>
      <p>Mọi con số, bản đồ và câu chuyện trong báo cáo này đến từ một chương trình máy tính chạy thử
      nghiệm, không phải từ một hệ thống đang hoạt động ngoài đời hay từ người dân thật. Cụ thể:</p>
      <ul>
        <li><strong>Bản đồ</strong> là do máy tính tự vẽ ra để có chỗ thử nghiệm, không phải bản đồ thật
        của một thành phố cụ thể nào.</li>
        <li><strong>Cơn lũ</strong> được tạo ra bằng công thức toán học đơn giản (nước lan dần theo
        khoảng cách), không phải từ ảnh vệ tinh hay dữ liệu khí tượng thật.</li>
        <li><strong>Lời cầu cứu (SOS)</strong> do máy tính tự sinh ra theo xác suất, dựa trên các quy
        luật giả định (ví dụ: chỗ đông dân và ngập sâu thì dễ có SOS hơn) &mdash; không phải người dân
        thật gửi.</li>
        <li><strong>Mạng lưới điện thoại "rỉ tai"</strong> chỉ là một mô hình tính toán trên máy tính,
        chưa được cài đặt và thử nghiệm trên điện thoại thật ngoài đời.</li>
      </ul>
      <p>Mục đích của bản mô phỏng này là kiểm tra xem <em>ý tưởng</em> có hợp lý và các thuật toán có
      hoạt động đúng như kỳ vọng hay không &mdash; đây là bước cần thiết trước khi đầu tư xây dựng một
      hệ thống thật, dùng dữ liệu bản đồ thật, ảnh vệ tinh thật, và thử nghiệm trên thiết bị thật.</p>
    </div>
  </section>

  <section class="report-section" id="tu-dien">
    <div class="section-head"><span class="eyebrow2">Tra cứu nhanh</span><h2>Từ điển thuật ngữ dễ hiểu</h2></div>
    <dl class="glossary">
      <div><dt>GIS (bản đồ số)</dt><dd>Một hệ thống lưu và tính toán trên bản đồ bằng máy tính, thay vì chỉ nhìn bản đồ giấy &mdash; giúp máy tính "biết" đường nào ở đâu, chỗ nào đang ngập.</dd></div>
      <div><dt>Mạng lưới mesh</dt><dd>Cách các điện thoại tự nối và chuyền tin cho nhau khi không có sóng viễn thông, giống trò chơi "rỉ tai".</dd></div>
      <div><dt>Gateway (trạm thu nhận)</dt><dd>Một điểm đặc biệt (ví dụ tại trạm cứu hộ) có thể nhận tín hiệu từ mạng lưới mesh và đưa vào hệ thống trung tâm.</dd></div>
      <div><dt>Trí tuệ nhân tạo (AI) hỗ trợ quyết định</dt><dd>Chương trình máy tính đưa ra gợi ý (ví dụ: ai cần cứu gấp) dựa trên dữ liệu, nhưng không tự ý ra quyết định cuối cùng thay con người.</dd></div>
      <div><dt>Thuật toán tìm đường (A*, Dijkstra)</dt><dd>Hai cách máy tính tự dò tìm con đường "rẻ" nhất (ngắn nhất hoặc an toàn nhất) giữa hai điểm trên bản đồ, giống cách GPS tìm đường, nhưng có tính thêm mức độ ngập.</dd></div>
      <div><dt>Kịch bản (scenario)</dt><dd>Một tình huống giả định được thử nghiệm riêng, ví dụ "lũ nhẹ, còn sóng điện thoại" hay "lũ nặng, mất hết sóng" &mdash; để xem hệ thống phản ứng khác nhau ra sao.</dd></div>
      <div><dt>Mô phỏng (simulation)</dt><dd>Một chương trình máy tính "giả lập" một tình huống thật để thử nghiệm ý tưởng một cách an toàn, trước khi làm thật ngoài đời.</dd></div>
    </dl>
  </section>

</main>

<footer>
  NeLu &middot; Báo cáo giải thích dễ hiểu &middot; tạo lúc {datetime.now().strftime("%Y-%m-%d %H:%M")} &middot;
  đây là tài liệu giải thích cho một dự án nghiên cứu mô phỏng, không phải hệ thống cứu hộ đang vận hành thật.
</footer>
'''

    html = f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>NeLu Hoạt Động Như Thế Nào</title>
<style>{CSS}</style>
</head>
<body>
{body}
</body>
</html>
"""
    OUTPUT_PATH.write_text(html, encoding="utf-8")
    return OUTPUT_PATH


if __name__ == "__main__":
    path = generate_explainer_report()
    print(f"[NeLu] Explainer report written to {path}")
