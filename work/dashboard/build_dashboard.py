"""Dựng dashboard.html (app nhiều trang) và dashboard.png (ảnh chụp đủ mọi trang).

Chạy từ thư mục gốc repo:
    python work/dashboard/build_dashboard.py

- Mở dashboard.html bằng trình duyệt: menu trái chuyển trang, rê chuột xem số,
  trang "Ngã rẽ" có nút chuyển phương án. Thêm ?print=1 vào URL để xem mọi trang
  xếp liền nhau (chế độ dùng để xuất dashboard.png).
- Heatmap trang "Trợ giảng AI" được tính trực tiếp từ data/05_tutor_chat.csv và
  data/01_learners.csv theo luật lọc N1 + cửa sổ N2 trong work/2-metrics-dashboard.md.
- Các con số khác lấy từ work/2-metrics-dashboard.md, work/3-labeling/agreement.md
  và work/4-segments.md.
- File đầu ra chỉ chứa số tổng hợp, không chứa mã học viên hay chữ người học.
"""
import collections
import csv
import datetime
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "work" / "dashboard"

# Bảng màu: teal = học sâu / tốt; cam = bị động / cảnh báo; xám = trung tính
TEAL = "#0D9488"
TEAL_D = "#0F766E"
TEAL_M = "#5EC4B6"
TEAL_L = "#B7E6DF"
AMBER = "#EA580C"
AMBER_L = "#FBCFAE"
GREY = "#D5DCE6"
INK = "#0B1220"
MUTED = "#6B7A90"


def vn(x, d=1):
    if isinstance(x, int):
        return f"{x:,}".replace(",", ".")
    return f"{x:.{d}f}".replace(".", ",")


# ---------------- dữ liệu ----------------
def heatmap_data():
    learners = {r["ma_hv"]: r["nhom_lop"] for r in csv.DictReader(
        open(ROOT / "data/01_learners.csv", encoding="utf-8-sig"))}
    bad = {k for k, v in learners.items() if v in {"dev", "labcoach-k3", "(không ghi)"}}
    bad.add("HVFF9D40")  # UAT ẩn trong lớp thật, xem N1
    grid = collections.Counter()
    total = 0
    for r in csv.DictReader(open(ROOT / "data/05_tutor_chat.csv", encoding="utf-8-sig")):
        if r["ma_hv"] in bad or r["thoi_diem_vn"] < "2026-10-06":
            continue
        if not r["vi_tri_trong_video_giay"] or not r["ngay_hoc"]:
            continue
        day = int(r["ngay_hoc"])
        if not 1 <= day <= 15:
            continue
        grid[(day, min(int(float(r["vi_tri_trong_video_giay"]) // 60), 5))] += 1
        total += 1
    return grid, total


# ---------------- xu hướng theo ngày / tuần (tính từ data gốc) ----------------
WEEKS = ["05/10", "12/10", "19/10", "26/10", "02/11", "09/11", "16/11", "23/11", "30/11"]


def _clean_rows(fname, bad):
    for r in csv.DictReader(open(ROOT / "data" / fname, encoding="utf-8-sig")):
        if r["ma_hv"] in bad:
            continue
        t = r.get("thoi_diem_vn") or r.get("tao_luc_vn") or ""
        if "2026-10-06" <= t[:10] <= "2026-11-30":
            yield r, t[:10]


def _week(d):
    day = datetime.date.fromisoformat(d)
    mon = day - datetime.timedelta(days=day.weekday())
    return mon.strftime("%d/%m")


def trend_data():
    learners = {r["ma_hv"]: r["nhom_lop"] for r in csv.DictReader(
        open(ROOT / "data/01_learners.csv", encoding="utf-8-sig"))}
    bad = {k for k, v in learners.items() if v in {"dev", "labcoach-k3", "(không ghi)"}} | {"HVFF9D40"}
    btn_prefix = ("giải thích giúp mình đoạn này trong bài giảng", "vì sao mình chọn sai câu này")

    daily = collections.defaultdict(set)
    wk_active = collections.defaultdict(set)
    wk_video = collections.defaultdict(set)
    wk_ai = collections.defaultdict(set)
    wk_nb = collections.defaultdict(set)
    wk_hours = collections.Counter()
    wk_typed = collections.Counter()
    wk_btn = collections.Counter()
    tot = {"video": [set(), 0], "ai": [set(), 0], "nb": [set(), 0]}

    for f in ["02_app_sessions.csv", "04_video_events.csv", "05_tutor_chat.csv",
              "06_ai_classmate_messages.csv", "07_notebook_entries.csv", "08_notebook_events.csv"]:
        for r, d in _clean_rows(f, bad):
            u, w = r["ma_hv"], _week(d)
            daily[d].add(u)
            wk_active[w].add(u)
            if f.startswith("04") and r["cac_doan_da_xem"]:
                secs = 0.0
                for part in r["cac_doan_da_xem"].split(";"):
                    a, _, b = part.partition("-")
                    try:
                        secs += max(float(b) - float(a), 0)
                    except ValueError:
                        pass
                if secs > 0:
                    wk_video[w].add(u)
                    wk_hours[w] += secs / 3600
                    tot["video"][0].add(u)
                    tot["video"][1] += 1
            elif f.startswith("05"):
                if r["cau_hoc_vien_viet"].strip().lower().startswith(btn_prefix):
                    wk_btn[w] += 1
                else:
                    wk_typed[w] += 1
                    wk_ai[w].add(u)
                    tot["ai"][0].add(u)
                tot["ai"][1] += 1
            elif f.startswith("07") or f.startswith("08"):
                wk_nb[w].add(u)
                tot["nb"][0].add(u)
                tot["nb"][1] += 1

    days = []
    d = datetime.date(2026, 10, 6)
    while d <= datetime.date(2026, 11, 30):
        days.append(d.isoformat())
        d += datetime.timedelta(days=1)
    n_active = len(set().union(*daily.values()))
    return {
        "days": days,
        "dau": [len(daily[x]) for x in days],
        "wk_active": [len(wk_active[w]) for w in WEEKS],
        "wk_video": [len(wk_video[w]) for w in WEEKS],
        "wk_ai": [len(wk_ai[w]) for w in WEEKS],
        "wk_nb": [len(wk_nb[w]) for w in WEEKS],
        "wk_hours": [round(wk_hours[w], 1) for w in WEEKS],
        "wk_typed": [wk_typed[w] for w in WEEKS],
        "wk_btn": [wk_btn[w] for w in WEEKS],
        "tot": {k: (len(v[0]), v[1]) for k, v in tot.items()},
        "n_active": n_active,
    }


def svg_daily(t):
    days, vals = t["days"], t["dau"]
    X0, X1, Y0, Y1 = 44, 1060, 24, 230
    vmax = 250

    def X(i): return X0 + (X1 - X0) * i / (len(days) - 1)

    def Y(v): return Y1 - (Y1 - Y0) * v / vmax
    o = ['<svg viewBox="0 0 1080 270" class="chart">']
    for v in range(0, vmax + 1, 50):
        o.append(f'<line x1="{X0}" x2="{X1}" y1="{Y(v)}" y2="{Y(v)}" class="grid"/>')
        o.append(f'<text x="{X0 - 10}" y="{Y(v) + 4}" text-anchor="end" class="ax">{v}</text>')
    # mốc sự kiện
    for dstr, label in (("2026-11-17", "17/11 · ra mắt Sổ hiểu bài"), ("2026-11-27", "27/11 · đợt học viên mới")):
        i = days.index(dstr)
        o.append(f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="{Y0}" y2="{Y1}" stroke="{AMBER}" stroke-dasharray="4 4" stroke-width="1.5"/>')
        o.append(f'<text x="{X(i) - 6:.1f}" y="{Y0 + 12}" text-anchor="end" font-size="12" font-weight="600" fill="{AMBER}">{label}</text>')
    line = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(vals))
    o.append('<defs><linearGradient id="g2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0D9488" stop-opacity=".25"/><stop offset="1" stop-color="#0D9488" stop-opacity="0"/></linearGradient></defs>')
    o.append(f'<polygon points="{X(0)},{Y(0)} {line} {X(len(vals) - 1)},{Y(0)}" fill="url(#g2)"/>')
    o.append(f'<polyline points="{line}" fill="none" stroke="{TEAL}" stroke-width="2.5" stroke-linejoin="round" class="draw" pathLength="1"/>')
    for i, (dstr, v) in enumerate(zip(days, vals)):
        lab = f"{dstr[8:]}/{dstr[5:7]}"
        o.append(f'<rect x="{X(i) - 9:.1f}" y="{Y0}" width="18" height="{Y1 - Y0}" fill="transparent" data-tip="{lab}: <b>{v}</b> người hoạt động"/>')
    for dstr in ("2026-10-06", "2026-10-13", "2026-10-20", "2026-10-27", "2026-11-03", "2026-11-10", "2026-11-17", "2026-11-24", "2026-11-30"):
        i = days.index(dstr)
        o.append(f'<text x="{X(i):.1f}" y="{Y1 + 22}" text-anchor="middle" class="ax">{dstr[8:]}/{dstr[5:7]}</text>')
    peak = max(range(len(vals)), key=lambda i: vals[i])
    o.append(f'<circle cx="{X(peak):.1f}" cy="{Y(vals[peak]):.1f}" r="5" fill="{TEAL}"/>')
    o.append(f'<text x="{X(peak) - 8:.1f}" y="{Y(vals[peak]) + 4:.1f}" text-anchor="end" font-size="13" font-weight="800" fill="{TEAL_D}">{vals[peak]} người · {days[peak][8:]}/{days[peak][5:7]}</text>')
    o.append('</svg>')
    return "".join(o)


def svg_weekly_lines(t):
    series = [("Xem video", t["wk_video"], TEAL), ("Tự hỏi AI", t["wk_ai"], AMBER), ("Sổ hiểu bài", t["wk_nb"], "#6366F1")]
    X0, X1, Y0, Y1 = 44, 640, 20, 250
    vmax = 300
    n = len(WEEKS)

    def X(i): return X0 + (X1 - X0) * i / (n - 1)

    def Y(v): return Y1 - (Y1 - Y0) * v / vmax
    o = ['<svg viewBox="0 0 660 290" class="chart">']
    for v in range(0, vmax + 1, 100):
        o.append(f'<line x1="{X0}" x2="{X1}" y1="{Y(v)}" y2="{Y(v)}" class="grid"/>')
        o.append(f'<text x="{X0 - 10}" y="{Y(v) + 4}" text-anchor="end" class="ax">{v}</text>')
    for i, w in enumerate(WEEKS):
        o.append(f'<text x="{X(i):.1f}" y="{Y1 + 22}" text-anchor="middle" class="ax">{w}</text>')
    o.append(f'<rect x="{X(n - 2):.1f}" y="{Y0}" width="{X(n - 1) - X(n - 2):.1f}" height="{Y1 - Y0}" fill="#F1F4F8"/>')
    o.append(f'<text x="{X(n - 1) - 4:.1f}" y="{Y0 + 14}" text-anchor="end" font-size="11" fill="{MUTED}">tuần 30/11 chỉ 1 ngày</text>')
    for name, vals, col in series:
        solid = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(vals[:-1]))
        o.append(f'<polyline points="{solid}" fill="none" stroke="{col}" stroke-width="2.5" stroke-linejoin="round"/>')
        o.append(f'<line x1="{X(n - 2):.1f}" y1="{Y(vals[-2]):.1f}" x2="{X(n - 1):.1f}" y2="{Y(vals[-1]):.1f}" stroke="{col}" stroke-width="2.5" stroke-dasharray="5 5"/>')
        for i, v in enumerate(vals):
            o.append(f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="4.5" fill="#fff" stroke="{col}" stroke-width="2.5" data-tip="{name} · tuần {WEEKS[i]}: <b>{v}</b> người"/>')
    nb_start = WEEKS.index("16/11")
    o.append(f'<line x1="{X(nb_start):.1f}" x2="{X(nb_start):.1f}" y1="{Y0}" y2="{Y1}" stroke="#6366F1" stroke-dasharray="3 4"/>')
    o.append(f'<text x="{X(nb_start) - 6:.1f}" y="{Y0 + 14}" text-anchor="end" font-size="11" fill="#6366F1">Sổ ra mắt</text>')
    o.append('</svg>')
    return "".join(o)


def svg_weekly_hours(t):
    hrs, viewers = t["wk_hours"], t["wk_video"]
    X0, X1, Y0, Y1 = 20, 1060, 28, 220
    n = len(WEEKS)
    step = (X1 - X0) / n
    hmax = max(hrs) * 1.15

    def Y(v): return Y1 - (Y1 - Y0) * v / hmax
    o = ['<svg viewBox="0 0 1080 270" class="chart">']
    o.append(f'<line x1="{X0}" x2="{X1}" y1="{Y1}" y2="{Y1}" class="grid"/>')
    for i, w in enumerate(WEEKS):
        cx = X0 + step * i + step / 2
        bw = step * 0.56
        col = GREY if i == n - 1 else TEAL
        o.append(f'<rect x="{cx - bw / 2:.1f}" y="{Y(hrs[i]):.1f}" width="{bw:.1f}" height="{Y1 - Y(hrs[i]):.1f}" rx="6" fill="{col}" data-tip="Tuần {w}: <b>{vn(hrs[i])} giờ</b> video đã phát · {viewers[i]} người xem"/>')
        o.append(f'<text x="{cx:.1f}" y="{Y(hrs[i]) - 8:.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="{INK}">{vn(hrs[i])}h</text>')
        o.append(f'<text x="{cx:.1f}" y="{Y1 + 20}" text-anchor="middle" class="ax">{w}</text>')
        o.append(f'<text x="{cx:.1f}" y="{Y1 + 36}" text-anchor="middle" font-size="11" fill="{MUTED}">{viewers[i]} người</text>')
    o.append('</svg>')
    return "".join(o)


def svg_weekly_msgs(t):
    typed, btn = t["wk_typed"], t["wk_btn"]
    X0, X1, Y0, Y1 = 44, 1060, 20, 220
    n = len(WEEKS)
    step = (X1 - X0) / n
    vmax = max(a + b for a, b in zip(typed, btn)) * 1.15

    def Y(v): return Y1 - (Y1 - Y0) * v / vmax
    o = ['<svg viewBox="0 0 1080 260" class="chart">']
    o.append(f'<line x1="{X0}" x2="{X1}" y1="{Y1}" y2="{Y1}" class="grid"/>')
    for i, w in enumerate(WEEKS):
        cx = X0 + step * i + step / 2
        bw = step * 0.5
        a, b = typed[i], btn[i]
        share = b / (a + b) * 100 if a + b else 0
        tip = f"Tuần {w}: <b>{a}</b> tin tự viết · <b>{b}</b> tin bấm nút ({share:.0f}%)"
        o.append(f'<g data-tip="{tip}"><rect x="{cx - bw / 2:.1f}" y="{Y(a):.1f}" width="{bw:.1f}" height="{Y1 - Y(a):.1f}" fill="{TEAL}" rx="3"/>')
        o.append(f'<rect x="{cx - bw / 2:.1f}" y="{Y(a + b):.1f}" width="{bw:.1f}" height="{Y(a) - Y(a + b):.1f}" fill="{AMBER_L}" rx="3"/></g>')
        if a + b >= 20:
            o.append(f'<text x="{cx:.1f}" y="{Y(a + b) - 8:.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="{INK}">{a + b}</text>')
            o.append(f'<text x="{cx + bw / 2 + 6:.1f}" y="{Y(a + b) + 12:.1f}" font-size="12" font-weight="600" fill="{AMBER}">{share:.0f}% nút</text>')
        elif a + b:
            o.append(f'<text x="{cx:.1f}" y="{Y(a + b) - 8:.1f}" text-anchor="middle" font-size="12" fill="{MUTED}">{a + b}</text>')
        o.append(f'<text x="{cx:.1f}" y="{Y1 + 20}" text-anchor="middle" class="ax">{w}</text>')
    o.append('</svg>')
    return "".join(o)


# ---------------- thành phần ----------------
def bar_rows(rows, maxv, name_w=150):
    """rows: (tên, giá trị %, số đếm hoặc None, màu)."""
    out = []
    for n, v, cnt, c in rows:
        tip = f"{n}: <b>{vn(v)}%</b>" + (f" ({cnt} tin)" if cnt is not None else "")
        out.append(
            f'<div class="hb" data-tip="{tip}" style="grid-template-columns:{name_w}px 1fr 64px">'
            f'<span class="hb-n">{n}</span><span class="track"><span class="fill" style="--w:{v / maxv * 100:.1f}%;background:{c}"></span></span>'
            f'<span class="hb-v">{vn(v)}%</span></div>')
    return "".join(out)


def stat(value, label, tone=""):
    return f'<div class="stat {tone}"><div class="sv">{value}</div><div class="sl">{label}</div></div>'


def kpi(page, label, value, frac, cmp, tag, tone=""):
    return f"""<a class="kpi {tone}" href="#{page}">
      <div class="k-top"><span>{label}</span><span class="tag">{tag}</span></div>
      <div class="k-val">{value}</div>
      <div class="k-frac">{frac}</div>
      <div class="k-cmp">{cmp}</div>
      <span class="k-go">Xem chi tiết →</span></a>"""


def svg_dropoff():
    pts = [(0, 100), (1.5, 59.6), (10, 50.9), (20, 49.0), (30, 48.0), (40, 46.9), (50, 45.9),
           (60, 45.2), (70, 44.5), (80, 44.0), (90, 43.2), (95, 42.3)]
    X0, X1, Y0, Y1 = 48, 700, 16, 260

    def X(p): return X0 + (X1 - X0) * p / 100

    def Y(v): return Y1 - (Y1 - Y0) * v / 100
    o = ['<svg viewBox="0 0 720 300" class="chart">']
    for v in (0, 25, 50, 75, 100):
        o.append(f'<line x1="{X0}" x2="{X1}" y1="{Y(v)}" y2="{Y(v)}" class="grid"/>')
        o.append(f'<text x="{X0 - 10}" y="{Y(v) + 4}" text-anchor="end" class="ax">{v}%</text>')
    for p in (0, 25, 50, 75, 100):
        o.append(f'<text x="{X(p)}" y="{Y1 + 22}" text-anchor="middle" class="ax">{p}%</text>')
    line = " ".join(f"{X(p):.1f},{Y(v):.1f}" for p, v in pts)
    o.append('<defs><linearGradient id="g1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0D9488" stop-opacity=".28"/><stop offset="1" stop-color="#0D9488" stop-opacity="0"/></linearGradient></defs>')
    o.append(f'<polygon points="{X(0)},{Y(0)} {line} {X(95):.1f},{Y(0)}" fill="url(#g1)"/>')
    o.append(f'<polyline points="{line}" fill="none" stroke="{TEAL}" stroke-width="3" stroke-linejoin="round" class="draw" pathLength="1"/>')
    for p, v in pts[1:]:
        o.append(f'<circle cx="{X(p):.1f}" cy="{Y(v):.1f}" r="5" fill="#fff" stroke="{TEAL}" stroke-width="2.5" data-tip="Mốc {vn(p)}% video: còn <b>{vn(v)}%</b> lượt xem"/>')
    o.append(f'<rect x="{X(0) - 2}" y="{Y(100)}" width="8" height="{Y(59.6) - Y(100):.1f}" rx="4" fill="{AMBER}"/>')
    o.append(f'<text x="{X(0) + 20}" y="{Y(84)}" font-size="22" font-weight="800" fill="{AMBER}">−40,4%</text>')
    o.append(f'<text x="{X(0) + 20}" y="{Y(84) + 20}" font-size="13" fill="{MUTED}">mở trang nhưng không bấm phát</text>')
    o.append('</svg>')
    return "".join(o)


def svg_heatmap(grid, total):
    x0, y0, cw, ch = 70, 30, 82, 24
    vmax = max(grid.values())
    o = ['<svg viewBox="0 0 570 420" class="chart hm">']
    for c in range(6):
        o.append(f'<text x="{x0 + c * cw + cw / 2}" y="16" text-anchor="middle" class="ax">phút {c}–{c + 1}</text>')
    for i, d in enumerate(range(1, 16)):
        y = y0 + i * ch
        o.append(f'<text x="{x0 - 10}" y="{y + ch / 2 + 4}" text-anchor="end" class="ax">Ngày {d}</text>')
        for c in range(6):
            v = grid[(d, c)]
            t = (v / vmax) ** 0.6 if v else 0
            col = f"rgb({int(240 - 227 * t)},{int(244 - 96 * t)},{int(248 - 112 * t)})"
            o.append(f'<rect x="{x0 + c * cw + 2}" y="{y + 2}" width="{cw - 4}" height="{ch - 4}" rx="4" fill="{col}" class="cell" data-tip="Ngày {d} · phút {c}–{c + 1}: <b>{v} tin</b>"/>')
            if v >= 40:
                o.append(f'<text x="{x0 + c * cw + cw / 2}" y="{y + ch / 2 + 4}" text-anchor="middle" font-size="11" font-weight="700" fill="#fff" pointer-events="none">{v}</text>')
    o.append(f'<text x="{x0}" y="{y0 + 15 * ch + 24}" class="ax">Rê chuột vào ô để xem số tin · N = {vn(total)} tin có vị trí trong video</text>')
    o.append('</svg>')
    return "".join(o)


def svg_notebook_daily():
    days = ["17/11", "18/11", "19/11", "20/11", "21/11", "22/11", "23/11", "24/11", "25/11", "26/11", "27/11", "28/11", "29/11", "30/11"]
    opened = [10, 10, 8, 7, 4, 7, 9, 5, 8, 8, 44, 11, 7, 7]
    wrote = [3, 1, 1, 1, 0, 2, 1, 1, 2, 4, 8, 0, 1, 2]
    X0, X1, Y0, Y1 = 34, 545, 24, 230
    step = (X1 - X0) / len(days)

    def Y(v): return Y1 - (Y1 - Y0) * v / 48
    o = ['<svg viewBox="0 0 560 270" class="chart hm">']
    for v in (0, 12, 24, 36, 48):
        o.append(f'<line x1="{X0}" x2="{X1}" y1="{Y(v)}" y2="{Y(v)}" class="grid"/>')
        o.append(f'<text x="{X0 - 8}" y="{Y(v) + 4}" text-anchor="end" class="ax">{v}</text>')
    for i, d in enumerate(days):
        cx = X0 + step * i + step / 2
        w = step * 0.58
        tip = f"{d}: mở <b>{opened[i]}</b> · viết <b>{wrote[i]}</b>"
        o.append(f'<g data-tip="{tip}"><rect x="{cx - w / 2:.1f}" y="{Y(opened[i]):.1f}" width="{w:.1f}" height="{Y1 - Y(opened[i]):.1f}" rx="5" fill="{GREY}"/>')
        if wrote[i]:
            o.append(f'<rect x="{cx - w / 2:.1f}" y="{Y(wrote[i]):.1f}" width="{w:.1f}" height="{Y1 - Y(wrote[i]):.1f}" rx="5" fill="{TEAL}"/>')
        o.append('</g>')
        if i % 3 == 0 or i == 10 or i == 13:
            o.append(f'<text x="{cx:.1f}" y="{Y1 + 20}" text-anchor="middle" class="ax">{d}</text>')
    cx = X0 + step * 10 + step / 2
    o.append(f'<text x="{cx - 28:.1f}" y="{Y(44) + 12:.1f}" text-anchor="end" font-size="13" fill="{INK}"><tspan font-weight="700">27/11</tspan> sóng học viên mới</text>')
    o.append('</svg>')
    return "".join(o)


# ---------------- trang ----------------
def page(pid, title, sub, body):
    return f"""<section class="page" id="{pid}">
  <header class="ph"><div><h1>{title}</h1><p>{sub}</p></div></header>
  {body}
</section>"""


def build():
    grid, total = heatmap_data()
    assert total == 1272, total  # khớp số đã báo cáo ở Chặng 2
    t = trend_data()
    assert t['n_active'] == 588, t['n_active']  # khớp mẫu số N2
    tv, ta, tn = t['tot']['video'], t['tot']['ai'], t['tot']['nb']

    # ----- Tổng quan -----
    kpis = "".join([
        kpi("nhom", "Học sâu · North Star", "19,4%", "114 / 588 học viên", "Có tự hỏi AI: <b>65%</b> xem hết video, không hỏi: <b>18%</b>", "Outcome", "ns"),
        kpi("video", "Kích hoạt 7 ngày", "40,4%", "216 / 534 học viên mới", "Chỉ tính xem hết video: <b>33,1%</b>", "Outcome"),
        kpi("video", "Xem hết video", "42,5%", "2.095 / 4.926 lượt xem", "Nếu đã bấm phát: <b>71,4%</b>", "Outcome"),
        kpi("nhom", "Quay lại tuần 1", "21,7%", "112 / 515 học viên", "Tuần 2 còn <b>14,3%</b>", "Outcome"),
        kpi("ai", "Tự hỏi trợ giảng AI", "29,6%", "174 / 588 học viên", "Chỉ <b>20%</b> số tin là hỏi sâu", "Output"),
        kpi("so", "Viết Sổ hiểu bài", "7,7%", "24 / 313 học viên", "Mở tab: <b>35,8%</b> · AI p95 <b>5,6s</b>", "Canh chừng", "gd"),
    ])
    insights = [
        ("video", "Video", "40% lượt mở video không phát giây nào", "Đã bấm phát thì 71% xem hết. Vấn đề ở bước bắt đầu, không ở nội dung."),
        ("ai", "Trợ giảng AI", "Chỉ 20% tin nhắn AI là hỏi sâu", "49,7% là bấm nút, cộc lốc hoặc ngoài bài. Gần nửa số tin là xin giải thích khái niệm."),
        ("so", "Sổ hiểu bài", "78,6% mở Sổ rồi không viết", "Nhưng 2/3 người đã viết quay lại sửa sau nhận xét: nút thắt là bước bắt đầu viết."),
    ]
    ins_html = "".join(
        f'<a class="ins" href="#{p}"><span class="ins-tag">{t}</span><div class="ins-h">{h}</div><div class="ins-d">{d}</div></a>'
        for p, t, h, d in insights)
    overview = f"""
  <div class="hero">
    <div class="hero-l">
      <div class="eyebrow">Trả lời sếp</div>
      <div class="hero-v">Chưa đủ chứng cứ sản phẩm giúp hiểu bài trên diện rộng.</div>
      <div class="hero-s">AI <b>đáng đầu tư tiếp</b>, nhưng tập trung sửa lỗi ngữ cảnh của Snoop và giảm ma sát khi bắt đầu viết Sổ, chưa nên thêm tính năng mới.</div>
    </div>
    <div class="hero-r">
      <div class="hn"><b>19,4%</b><span>học viên vừa xem hết video vừa tự hỏi AI hoặc viết Sổ</span></div>
      <div class="hn"><b>20,0%</b><span>tin nhắn AI là hỏi sâu hoặc nêu ý riêng</span></div>
      <div class="hn"><b>Thiếu</b><span>log kết quả quiz trước và sau, nên chưa đo trực tiếp được "hiểu bài"</span></div>
    </div>
  </div>
  <h2 class="sh">6 chỉ số chính <span>bấm vào thẻ để xem chi tiết</span></h2>
  <div class="g3">{kpis}</div>
  <h2 class="sh">Xu hướng <span>rê chuột để xem số từng ngày, từng tuần</span></h2>
  <div class="card" style="margin-bottom:20px"><div class="ct">Người hoạt động mỗi ngày</div><div class="cs">Học viên sạch có ít nhất 1 dấu vết ở bất kỳ file nào · 06/10–30/11 · tổng {t['n_active']} người</div>{svg_daily(t)}</div>
  <div class="g21">
    <div class="card"><div class="ct">Số người dùng từng tính năng mỗi tuần</div><div class="cs"><span class="lg" style="background:{TEAL}"></span>Xem video (phát &gt;0s) <span class="lg" style="background:{AMBER}"></span>Tự hỏi AI (không tính nút) <span class="lg" style="background:#6366F1"></span>Sổ hiểu bài (mở hoặc viết)</div>{svg_weekly_lines(t)}</div>
    <div class="card"><div class="ct">Mức dùng từng tính năng · cả giai đoạn</div><div class="cs">% trên {t['n_active']} người hoạt động 06/10–30/11</div>
      <table class="tbl usage"><thead><tr><th>Tính năng</th><th>Người dùng</th><th>% hoạt động</th><th>Thao tác</th></tr></thead><tbody>
      <tr><th>Xem video (phát &gt;0s)</th><td><b>{vn(tv[0])}</b></td><td>{vn(tv[0] / t['n_active'] * 100)}%</td><td>{vn(tv[1])}</td></tr>
      <tr><th>Tự hỏi AI</th><td><b>{vn(ta[0])}</b></td><td>{vn(ta[0] / t['n_active'] * 100)}%</td><td>{vn(ta[1])}</td></tr>
      <tr><th>Sổ hiểu bài</th><td><b>{vn(tn[0])}</b></td><td>{vn(tn[0] / t['n_active'] * 100)}%</td><td>{vn(tn[1])}</td></tr>
      </tbody></table>
      <div class="note">Thao tác: video = số lần ghi có đoạn phát mới (file 04); AI = số tin đã gửi, gồm cả tin bấm nút (file 05); Sổ = số dòng ở file 07 và 08. Sổ chỉ có từ 17/11 nên % của Sổ tính trên cả giai đoạn sẽ thấp hơn thực tế.</div></div>
  </div>
  <h2 class="sh">3 phát hiện</h2>
  <div class="g3">{ins_html}</div>"""

    # ----- Video -----
    methods = bar_rows([
        ("Gộp đoạn, ≥80% (chọn)", 42.5, None, TEAL),
        ("Sự kiện video_ended", 40.1, None, GREY),
        ("Cộng thẳng đoạn, ≥80%", 43.4, None, GREY),
        ("Chia theo lượt mở", 23.0, None, GREY)], 50, 170)
    video = f"""
  <div class="stats">{stat("40,4%", "lượt xem dừng ở giây 0", "warn")}{stat("71,4%", "xem hết, nếu đã bấm phát", "good")}{stat("83,1%", "đi tiếp tới 95% sau khi qua 10% đầu")}{stat("87", "cặp có video_ended dù xem &lt;80%", "warn")}</div>
  <div class="g21">
    <div class="card"><div class="ct">Người học bỏ dở ở đâu?</div><div class="cs">% lượt xem (học viên × video) còn xem tới từng mốc · N = 4.926</div>{svg_dropoff()}</div>
    <div class="card"><div class="ct">Cách đo "xem hết" đổi số ra sao</div><div class="cs">Ngã rẽ N3 · % trên 4.926 lượt xem</div>{methods}
      <div class="note">Nhóm chọn <b>gộp đoạn đã xem, ≥80% độ dài</b>: không đếm trùng đoạn xem lại (cộng thẳng cho 948 lượt vượt 100%), và không bị lừa khi tua thẳng tới cuối video.</div></div>
  </div>"""

    video += f"""
  <div class="card" style="margin-top:20px"><div class="ct">Giờ video đã phát mỗi tuần</div><div class="cs">Tổng độ dài các đoạn đã phát (tính cả đoạn xem lại) · dưới mỗi cột: số người có phát &gt;0s · tuần 30/11 chỉ có 1 ngày</div>{svg_weekly_hours(t)}</div>"""

    # ----- Trợ giảng AI -----
    icap = [("Không về bài", 12.0, GREY, INK), ("Bị động", 37.7, AMBER_L, INK), ("Chủ động", 30.3, TEAL_L, INK),
            ("Đào sâu", 14.0, TEAL_M, "#fff"), ("Kiến tạo", 6.0, TEAL_D, "#fff")]
    stack = "".join(
        f'<span class="seg-s" data-tip="{n}: <b>{vn(v)}%</b>" style="--w:{v}%;background:{c};color:{fc}">{vn(v) + "%" if v >= 10 else ""}</span>'
        for n, v, c, fc in icap)
    stack_lbl = "".join(f'<span><i style="background:{c}"></i>{n} <b>{vn(v)}%</b></span>' for n, v, c, _ in icap)
    labels_a = bar_rows([
        ("bam_nut", 32.0, 96, AMBER_L), ("tu_hoi", 30.3, 91, TEAL_L), ("hoi_sau", 14.0, 42, TEAL_M),
        ("ngoai_bai", 6.7, 20, GREY), ("neu_y_rieng", 6.0, 18, TEAL_D), ("dap_ngan", 5.7, 17, AMBER_L),
        ("coc_loc", 5.3, 16, GREY)], 32.0, 110)
    needs = bar_rows([
        ("Giải thích khái niệm", 46.3, 139, TEAL), ("Kiểm chứng hiểu biết", 12.0, 36, TEAL_L),
        ("Chữa bài / quiz", 11.7, 35, TEAL_L), ("Xã giao, thử hệ thống", 11.0, 33, GREY),
        ("Tóm tắt, định hướng", 6.7, 20, TEAL_L), ("Ứng dụng, mở rộng", 5.0, 15, TEAL_L),
        ("Xin ví dụ dễ hiểu hơn", 4.7, 14, TEAL_L), ("Khác", 2.7, 8, GREY)], 46.3, 160)
    ai = f"""
  <div class="stats">{stat("29,6%", "học viên tự viết hỏi AI (174 / 588)", "good")}{stat("32,5%", "số tin là bấm nút tự điền", "warn")}{stat("1,02%", "lời bạn học AI được trả lời")}{stat("5,57s", "độ trễ AI p95")}</div>
  <div class="g2">
    <div class="card"><div class="ct">Hỏi ở đâu trong bài?</div><div class="cs">Số tin theo ngày học × phút trong video</div>{svg_heatmap(grid, total)}</div>
    <div class="card"><div class="ct">Người học chủ động tới đâu?</div><div class="cs">Bộ nhãn A trên 300 tin ngẫu nhiên · model khớp nhãn tay 73,3%, bằng mức hai người khớp nhau</div>
      <div class="stack">{stack}</div><div class="slbl">{stack_lbl}</div>
      <div class="sub2">Theo nhãn</div>{labels_a}</div>
  </div>
  <div class="card"><div class="ct">Người học cần gì khi nhắn AI?</div><div class="cs">Bộ nhãn B, cùng 300 tin · nhãn "Khác" dưới 10%</div><div class="cols2"><div>{needs}</div><div class="note big">Gần <b>một nửa</b> số tin là xin giải thích khái niệm đã có trong bài. Làm tốt việc này ngay trên slide (giải thích tại chỗ, ví dụ thứ hai) có lợi hơn thêm tính năng mới.</div></div></div>"""

    ai += f"""
  <div class="card" style="margin-top:20px"><div class="ct">Số tin nhắn AI mỗi tuần</div><div class="cs"><span class="lg" style="background:{TEAL}"></span>Tin tự viết <span class="lg" style="background:{AMBER_L}"></span>Tin do bấm nút tự điền · tin có thời điểm trong 06/10–30/11</div>{svg_weekly_msgs(t)}</div>"""

    # ----- Sổ hiểu bài -----
    funnel = [("Hoạt động từ 17/11", 313, 100.0, GREY, ""), ("Mở tab Sổ", 112, 35.8, TEAL_L, "35,8%"),
              ("Viết ≥1 ý", 24, 7.7, TEAL_M, "21,4%"), ("Nhờ nhận xét lại ≥2 lần", 16, 5.1, TEAL, "66,7%"),
              ("Ôn tập", 5, 1.6, TEAL_D, "")]
    fun_html = "".join(
        f'<div class="fn" data-tip="{n}: <b>{v}</b> người ({vn(p)}%)"><span class="fn-n">{n}</span>'
        f'<span class="track tall"><span class="fill" style="--w:{max(p, 1.5)}%;background:{c}"></span></span>'
        f'<span class="fn-v">{v}</span><span class="fn-c">{("↓ " + cv) if cv else ""}</span></div>'
        for n, v, p, c, cv in funnel)
    notebook = f"""
  <div class="stats">{stat("7,7%", "viết ≥1 ý (24 / 313)", "good")}{stat("78,6%", "mở Sổ rồi bỏ, không viết", "warn")}{stat("66,7%", "người viết quay lại sửa", "good")}{stat("57,6%", "số ý do 40 pro user viết")}</div>
  <div class="g2">
    <div class="card"><div class="ct">Phễu từ ngày ra mắt 17/11</div><div class="cs">Số học viên ở mỗi bước · ↓ là tỷ lệ chuyển từ bước trước</div>{fun_html}</div>
    <div class="card"><div class="ct">Theo từng ngày</div><div class="cs"><span class="lg" style="background:{GREY}"></span>Mở tab Sổ <span class="lg" style="background:{TEAL}"></span>Viết ≥1 ý · số học viên mỗi ngày</div>{svg_notebook_daily()}</div>
  </div>"""

    # ----- Nhóm người dùng -----
    seg_metrics = [("Ngày hoạt động", 1.3, 4.8, 8.4), ("Video xem hết", 0.0, 5.0, 17.1), ("Phút thực xem", 0.8, 21.8, 68.6),
                   ("Tin tự hỏi AI", 0.5, 1.3, 14.4), ("Trả lời bạn học AI", 0.0, 0.1, 3.1), ("Có viết Sổ (%)", 1.1, 5.0, 17.5)]
    seg_rows = "".join(
        f'<tr><th>{n}</th>' + "".join(
            f'<td data-tip="{n}: <b>{vn(v)}</b>"><span class="track sm"><span class="fill" style="--w:{max(v / max(a, b, c) * 100, 2):.0f}%;background:{col}"></span></span><b>{vn(v)}</b></td>'
            for v, col in zip((a, b, c), (GREY, TEAL_L, TEAL))) + '</tr>'
        for n, a, b, c in seg_metrics)
    pros = [("Pro #1", "Dùng đủ 3 tính năng", 21.6, "53 video · 19 ý Sổ", "2/5", True),
            ("Pro #2", "Đối thoại phản biện", 44.7, "21 video · 0 ý Sổ", "5/5", True),
            ("Pro #3", "Hệ thống hoá bằng Sổ", 46.2, "12 video · 7 ý Sổ", "4/5", True),
            ("Pro #4", "Nhắn nhiều ở giây 0", 8.2, "4 video · 0 ý Sổ", "3/5", False)]
    pro_html = "".join(
        f'<div class="pro"><div class="pro-h"><b>{a}</b><span>{b}</span><span class="chip {"ok" if ok else "no"}">{"Sâu thật" if ok else "Nhiều mà nông"}</span></div>'
        f'<div class="pro-b"><span class="track"><span class="fill" style="--w:{v / 50 * 100:.0f}%;background:{TEAL if ok else AMBER}"></span></span><b>{vn(v)}%</b></div>'
        f'<div class="pro-m">{m} · AI trả lời đạt {g}</div></div>'
        for a, b, v, m, g, ok in pros)
    segments = f"""
  <div class="segs">
    <div class="sg"><span class="dot" style="background:{GREY}"></span><div class="sg-n">Ghé qua</div><div class="sg-v">266<small>45,2%</small></div><div class="sg-d">≤2 ngày, chưa xem hết video nào</div></div>
    <div class="sg"><span class="dot" style="background:{TEAL_L}"></span><div class="sg-n">Học đều</div><div class="sg-v">282<small>48,0%</small></div><div class="sg-d">≥3 ngày hoặc ≥1 video xem hết</div></div>
    <div class="sg pro-c"><span class="dot" style="background:{TEAL}"></span><div class="sg-n">Pro user</div><div class="sg-v">40<small>6,8%</small></div><div class="sg-d">≥4 ngày, ≥3 video, chủ động với AI hoặc Sổ</div></div>
  </div>
  <div class="g2">
    <div class="card"><div class="ct">Ba nhóm khác nhau thế nào?</div><div class="cs">Trung bình mỗi người · mỗi hàng có thang riêng · đã loại tin bấm nút</div>
      <table class="tbl"><thead><tr><th></th><th>Ghé qua</th><th>Học đều</th><th>Pro user</th></tr></thead><tbody>{seg_rows}</tbody></table></div>
    <div class="card"><div class="ct">4 pro user có học sâu thật không?</div><div class="cs">% tin là hỏi sâu hoặc nêu ý riêng · gắn nhãn A cho toàn bộ 151 tin</div>{pro_html}</div>
  </div>"""

    # ----- Ngã rẽ -----
    forks = [
        ("N1", "Lọc tài khoản nào?", "Số tài khoản có hoạt động", [
            ("Lọc 80 TK (chọn)", "673", 673 / 686 * 100, "Lọc nhóm dev, labcoach-k3, (không ghi) và 1 tài khoản UAT ẩn tìm thấy nhờ hành vi. Tin chat 2.033, người viết Sổ 24.", True),
            ("Chỉ lọc theo tên nhóm", "683", 683 / 686 * 100, "Bỏ lọt tài khoản UAT ẩn và nhóm tester nộp Sổ rỗng ngày 17/11. Tin chat 2.079, người viết Sổ 27.", False),
            ("Không lọc", "686", 100, "Kỹ sư dev đứng top người nhắn AI; tin chat 2.213, người viết Sổ 28.", False)]),
        ("N2", "Ai là người hoạt động, trong khoảng nào?", "% học viên tự hỏi AI (gồm cả nút)", [
            ("Cửa sổ 06/10–30/11 (chọn)", "34,7%", 34.7, "204 / 588. Mọi file đều đã bắt đầu ghi, tử số và mẫu số cùng khoảng thời gian.", True),
            ("Toàn kỳ 16/09–30/11", "43,1%", 43.1, "290 / 673. File chat ghi từ 16/09 nhưng file video từ 06/10: thổi phồng tỷ lệ AI thêm 8,4 điểm.", False),
            ("Chia cho tổng tài khoản", "14,3%", 14.3, "Chia cho 2.035 tài khoản, gồm 1.429 tài khoản chưa từng vào app.", False)]),
        ("N3", "Thế nào là xem hết video?", "% lượt xem (học viên × video) xem hết", [
            ("Gộp đoạn, ≥80% (chọn)", "42,5%", 42.5, "2.095 / 4.926. Đoạn xem lại chỉ tính một lần.", True),
            ("Sự kiện video_ended", "40,1%", 40.1, "87 lượt tua thẳng tới cuối vẫn được tính, và bỏ sót 205 lượt thật sự xem ≥80%.", False),
            ("Cộng thẳng các đoạn", "43,4%", 43.4, "Đoạn xem lại bị cộng hai lần: 948 lượt ra hơn 100%.", False),
            ("Chia theo lượt mở", "23,0%", 23.0, "Đơn vị là mỗi lần mở video (9.654), nên người xem qua nhiều lần bị tính thành chưa xong.", False)]),
        ("N4", "Ai là người dùng Sổ hiểu bài?", "% học viên dùng Sổ", [
            ("Viết ≥1 ý / hoạt động từ 17/11 (chọn)", "7,7%", 7.7, "24 / 313. Mẫu số công bằng với tính năng ra mắt 17/11.", True),
            ("Mở tab là dùng", "35,8%", 35.8, "112 / 313. Cao gấp 4,7 lần, nhưng 78,6% người mở không viết gì.", False),
            ("Chia cho hoạt động từ 06/10", "4,1%", 4.1, "24 / 588. Tính cả người chưa từng thấy tính năng.", False)]),
        ("N5", "Thế nào là quay lại?", "% học viên quay lại ≥2 lần", [
            ("Đếm ngày có hoạt động (chọn)", "68,0%", 68.0, "400 / 588 có ≥2 ngày hoạt động khác nhau.", True),
            ("Đếm số phiên", "55,4%", 55.4, "326 / 588. Sai cả hai chiều: 95 người học nhiều ngày trên một phiên để tab mở, 21 người mở 2 phiên trong 1 ngày rồi bỏ.", False)]),
    ]
    fork_html = []
    for code, q, metric, opts in forks:
        data = json.dumps([{"l": l, "v": v, "p": round(p, 1), "n": n, "c": c} for l, v, p, n, c in opts], ensure_ascii=False)
        btns = "".join(f'<button class="{"on" if c else ""}" data-i="{i}">{l}</button>' for i, (l, _, _, _, c) in enumerate(opts))
        l0, v0, p0, n0, _ = opts[0]
        fork_html.append(f"""<div class="fork card" data-opts='{data}'>
      <div class="fk-h"><span class="fk-code">{code}</span><div class="ct">{q}</div></div>
      <div class="segc">{btns}</div>
      <div class="fk-body"><div class="fk-num"><div class="fk-v">{v0}</div><div class="fk-m">{metric}</div>
        <span class="track"><span class="fill fk-bar" style="--w:{p0}%;background:{TEAL}"></span></span><span class="fk-badge">Phương án nhóm chọn</span></div>
        <div class="fk-note">{n0}</div></div></div>""")
    defs = [
        ("Học sâu · North Star", "Vừa xem hết ≥1 video (gộp đoạn, ≥80%) vừa có ≥1 tin tự hỏi AI hoặc ≥1 ý trong Sổ", "588 học viên hoạt động 06/10–30/11"),
        ("Kích hoạt 7 ngày", "Trong 7 ngày kể từ ngày hoạt động đầu tiên có ≥1 hành vi giá trị (xem hết video, tự hỏi AI, viết Sổ)", "534 học viên có ngày đầu ≤ 23/11"),
        ("Xem hết video", "Lượt xem (học viên × video) có phần đã xem, gộp đoạn trùng, ≥80% độ dài", "4.926 lượt có độ dài video"),
        ("Quay lại tuần 1", "Ngày 7–13 sau ngày đầu có phát video &gt;0s, tự hỏi AI hoặc viết Sổ", "515 học viên có ngày đầu ≤ 16/11"),
        ("Tự hỏi trợ giảng AI", "Gửi ≥1 tin tự viết; không tính tin do bấm nút tự điền", "588 học viên hoạt động 06/10–30/11"),
        ("Viết Sổ hiểu bài", "Viết ≥1 ý có nội dung. Canh chừng: 61,4% lần ghi video do chuyển tab, độ trễ AI p95", "313 học viên hoạt động từ 17/11"),
    ]
    defs_html = "".join(f"<tr><th>{a}</th><td>{b}</td><td>{c}</td></tr>" for a, b, c in defs)
    method = f"""
  <div class="g2 forks">{''.join(fork_html)}</div>
  <h2 class="sh">Định nghĩa 6 chỉ số chính</h2>
  <div class="card flat"><table class="tbl defs"><thead><tr><th>Chỉ số</th><th>Cách tính</th><th>Mẫu số</th></tr></thead><tbody>{defs_html}</tbody></table></div>
  <p class="foot">Đã lọc 80 tài khoản không phải người học. Chi tiết từng ngã rẽ: work/2-metrics-dashboard.md · Heatmap tính lại bằng work/dashboard/build_dashboard.py · Trang chỉ chứa số tổng hợp.</p>"""

    pages_def = [
        ("tong-quan", "Tổng quan", ICON_HOME, "Sản phẩm có giúp người học hiểu bài trước buổi lớp?", "Phần A · cho sếp đọc trong 30 giây", overview),
        ("video", "Video", ICON_PLAY, "Video bài giảng", "Phần B · người học bỏ dở ở đâu", video),
        ("ai", "Trợ giảng AI", ICON_CHAT, "Trợ giảng AI", "Phần B · hỏi lúc nào, chủ động tới đâu, cần gì", ai),
        ("so", "Sổ hiểu bài", ICON_BOOK, "Sổ hiểu bài", "Phần B · từ ngày ra mắt 17/11, ai dùng và dùng tới đâu", notebook),
        ("nhom", "Nhóm người dùng", ICON_USERS, "Nhóm người dùng", "Phần C · 588 học viên chia theo số đếm hành vi", segments),
        ("nga-re", "Ngã rẽ & cách tính", ICON_FORK, "Ngã rẽ và cách tính", "Bấm từng phương án để xem số đổi ra sao", method),
    ]
    nav = "".join(f'<a href="#{pid}" data-p="{pid}">{icon}<span>{name}</span></a>' for pid, name, icon, _, _, _ in pages_def)
    pages_html = "".join(page(pid, t, s, b) for pid, _, _, t, s, b in pages_def)

    html = TEMPLATE.replace("%%NAV%%", nav).replace("%%PAGES%%", pages_html)
    (OUT / "dashboard.html").write_text(html, encoding="utf-8")
    print("wrote", OUT / "dashboard.html")


def _icon(path):
    return f'<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{path}</svg>'


ICON_HOME = _icon('<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>')
ICON_PLAY = _icon('<rect x="2" y="4" width="20" height="16" rx="3"/><path d="M10 9l5 3-5 3z"/>')
ICON_CHAT = _icon('<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/>')
ICON_BOOK = _icon('<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V3H6.5A2.5 2.5 0 0 0 4 5.5z"/><path d="M4 19.5A2.5 2.5 0 0 0 6.5 22H20v-5"/>')
ICON_USERS = _icon('<circle cx="9" cy="8" r="3.5"/><path d="M2 21c0-3.9 3.1-7 7-7s7 3.1 7 7"/><circle cx="17.5" cy="9" r="2.5"/><path d="M17 14c2.8.3 5 2.6 5 5.5"/>')
ICON_FORK = _icon('<circle cx="6" cy="5" r="2.5"/><circle cx="18" cy="5" r="2.5"/><circle cx="12" cy="19" r="2.5"/><path d="M6 7.5v2a4 4 0 0 0 4 4h4a4 4 0 0 0 4-4v-2M12 13.5v3"/>')

TEMPLATE = r"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Preclass · Dashboard · Nhóm hehe</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
:root{--ink:#0B1220;--ink2:#334155;--muted:#6B7A90;--line:#E6EAF0;--bg:#F3F5F9;--card:#fff;
--teal:#0D9488;--teal-d:#0F766E;--teal-l:#B7E6DF;--amber:#EA580C;--amber-l:#FFF1E7;--side:#0B1220}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"Be Vietnam Pro","Segoe UI",system-ui,sans-serif;background:var(--bg);color:var(--ink);font-size:14px;line-height:1.5}
a{color:inherit;text-decoration:none}
b{font-weight:700}

/* ---------- sidebar ---------- */
.side{position:fixed;inset:0 auto 0 0;width:248px;background:var(--side);color:#C7D0DD;padding:26px 16px;display:flex;flex-direction:column;gap:6px}
.brand{display:flex;align-items:center;gap:10px;padding:0 10px 22px}
.logo{width:34px;height:34px;border-radius:10px;background:linear-gradient(135deg,#14B8A6,#0F766E);display:grid;place-items:center;color:#fff;font-weight:800}
.brand b{color:#fff;font-size:16px;display:block;line-height:1.2}
.brand small{font-size:12px;color:#7D8AA0}
.nav a{display:flex;align-items:center;gap:12px;padding:11px 12px;border-radius:10px;font-weight:500;color:#AEB9C9;transition:.15s}
.nav a:hover{background:#151F33;color:#fff}
.nav a.on{background:#14B8A61F;color:#5EEAD4}
.nav a.on svg{stroke:#5EEAD4}
.side-foot{margin-top:auto;font-size:12px;color:#6F7C92;padding:14px 12px 0;border-top:1px solid #1C2740;line-height:1.6}
.side-foot b{color:#C7D0DD;font-weight:600}

/* ---------- main ---------- */
main{margin-left:248px;padding:34px 40px 50px;max-width:1480px}
.page{display:none;animation:fade .35s ease}
.page.on{display:block}
@keyframes fade{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
.ph{margin-bottom:24px}
.ph h1{font-size:28px;font-weight:800;letter-spacing:-.02em;line-height:1.25}
.ph p{color:var(--muted);margin-top:4px}
.sh{font-size:16px;font-weight:700;margin:30px 0 14px;display:flex;align-items:baseline;gap:10px}
.sh span{font-size:13px;font-weight:400;color:var(--muted)}

.card{background:var(--card);border-radius:18px;padding:22px 24px;box-shadow:0 1px 2px #0B12200A,0 6px 24px #0B12200D}
.card.flat{padding:6px 10px}
.ct{font-size:16px;font-weight:700;letter-spacing:-.01em}
.cs{font-size:13px;color:var(--muted);margin:3px 0 16px}
.g2{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-bottom:20px}
.g21{display:grid;grid-template-columns:1.5fr 1fr;gap:20px}
.g3{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
.cols2{display:grid;grid-template-columns:1.4fr 1fr;gap:34px;align-items:center}
.note{font-size:13px;color:var(--ink2);background:#F6F8FB;border-radius:12px;padding:12px 14px;margin-top:16px}
.note.big{font-size:15px;line-height:1.6;margin:0;padding:20px 22px}
.foot{font-size:12px;color:var(--muted);margin-top:16px}

/* ---------- overview ---------- */
.hero{background:linear-gradient(120deg,#0B1220 0%,#12233A 60%,#0F3B3A 100%);color:#fff;border-radius:22px;padding:32px 36px;display:grid;grid-template-columns:1.25fr 1fr;gap:40px;box-shadow:0 10px 30px #0B122030}
.eyebrow{font-size:12px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#5EEAD4}
.hero-v{font-size:28px;font-weight:800;line-height:1.3;margin-top:10px;letter-spacing:-.01em}
.hero-s{font-size:15px;color:#C7D0DD;margin-top:12px;line-height:1.6}
.hero-s b{color:#5EEAD4}
.hero-r{display:flex;flex-direction:column;gap:14px;justify-content:center}
.hn{display:grid;grid-template-columns:110px 1fr;gap:14px;align-items:center;background:#FFFFFF0D;border:1px solid #FFFFFF14;border-radius:14px;padding:12px 16px}
.hn b{font-size:26px;font-weight:800;letter-spacing:-.02em}
.hn span{font-size:13px;color:#C7D0DD}
.kpi{background:#fff;border-radius:18px;padding:20px 22px;box-shadow:0 1px 2px #0B12200A,0 6px 24px #0B12200D;position:relative;transition:.2s;display:block;border:2px solid transparent}
.kpi:hover{transform:translateY(-3px);box-shadow:0 12px 32px #0B12201F}
.kpi.ns{border-color:var(--teal)}
.kpi.gd{border-color:#FDBA8C}
.k-top{display:flex;justify-content:space-between;align-items:center;font-weight:600;color:var(--ink2)}
.tag{font-size:11px;font-weight:700;padding:2px 9px;border-radius:999px;background:#EEF2F7;color:var(--muted)}
.kpi.ns .tag{background:#CCFBF1;color:var(--teal-d)}
.kpi.gd .tag{background:var(--amber-l);color:#C2410C}
.k-val{font-size:44px;font-weight:800;letter-spacing:-.03em;line-height:1.1;margin-top:8px}
.kpi.ns .k-val{color:var(--teal-d)}
.k-frac{color:var(--muted);font-size:13px}
.k-cmp{margin-top:14px;padding-top:12px;border-top:1px solid var(--line);font-size:13px;color:var(--ink2)}
.k-go{position:absolute;right:22px;bottom:20px;font-size:12px;font-weight:600;color:var(--teal);opacity:0;transition:.2s}
.kpi:hover .k-go{opacity:1}
.ins{background:#fff;border-radius:18px;padding:20px 22px;box-shadow:0 1px 2px #0B12200A,0 6px 24px #0B12200D;transition:.2s;display:block}
.ins:hover{transform:translateY(-3px)}
.ins-tag{font-size:12px;font-weight:700;color:var(--teal);text-transform:uppercase;letter-spacing:.06em}
.ins-h{font-size:18px;font-weight:700;margin-top:6px;line-height:1.35}
.ins-d{font-size:13px;color:var(--muted);margin-top:8px}

/* ---------- stats strip ---------- */
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-bottom:20px}
.stat{background:#fff;border-radius:16px;padding:16px 20px;box-shadow:0 1px 2px #0B12200A,0 6px 24px #0B12200D;border-left:4px solid #CBD5E1}
.stat.good{border-left-color:var(--teal)}
.stat.warn{border-left-color:var(--amber)}
.sv{font-size:28px;font-weight:800;letter-spacing:-.02em}
.stat.good .sv{color:var(--teal-d)}
.stat.warn .sv{color:var(--amber)}
.sl{font-size:13px;color:var(--muted)}

/* ---------- bars ---------- */
.track{display:block;background:#EEF2F7;height:14px;border-radius:999px;overflow:hidden}
.track.tall{height:30px;border-radius:10px}
.track.sm{display:inline-block;width:72px;height:10px;vertical-align:middle;margin-right:8px}
.fill{display:block;height:100%;border-radius:inherit;width:0;transition:width .8s cubic-bezier(.2,.8,.2,1)}
.page.on .fill,body.print .fill{width:var(--w)}
.hb{display:grid;align-items:center;gap:14px;margin:11px 0;font-size:13px;cursor:default}
.hb-n{text-align:right;color:var(--ink2)}
.hb-v{font-weight:700}
.stack{display:flex;height:56px;border-radius:14px;overflow:hidden;font-weight:700;font-size:14px}
.seg-s{display:flex;align-items:center;justify-content:center;width:var(--w)}
.slbl{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:12.5px;color:var(--ink2);margin:12px 0 4px}
.slbl span{white-space:nowrap}
.slbl i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;vertical-align:-1px}
svg.hm .ax{font-size:13px}
.sub2{font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin-top:18px}
.fn{display:grid;grid-template-columns:170px 1fr 50px 64px;gap:14px;align-items:center;margin:16px 0}
.fn-n{text-align:right;color:var(--ink2)}
.fn-v{font-size:18px;font-weight:800}
.fn-c{font-size:13px;font-weight:700;color:var(--teal)}
.lg{display:inline-block;width:11px;height:11px;border-radius:3px;margin:0 6px 0 4px;vertical-align:-1px}

/* ---------- segments ---------- */
.segs{display:grid;grid-template-columns:repeat(3,1fr);gap:20px;margin-bottom:20px}
.sg{background:#fff;border-radius:18px;padding:20px 22px;box-shadow:0 1px 2px #0B12200A,0 6px 24px #0B12200D;position:relative}
.sg .dot{position:absolute;right:22px;top:24px;width:14px;height:14px;border-radius:4px}
.sg-n{font-weight:600;color:var(--ink2)}
.sg-v{font-size:40px;font-weight:800;letter-spacing:-.03em}
.sg-v small{font-size:15px;color:var(--muted);font-weight:600;margin-left:8px}
.sg-d{font-size:13px;color:var(--muted)}
.sg.pro-c{background:linear-gradient(135deg,#F0FDFA,#E0F5F1)}
.tbl{width:100%;border-collapse:collapse;font-size:13px}
.tbl thead th{text-align:left;color:var(--muted);font-weight:600;padding:0 8px 10px;font-size:12px}
.tbl tbody th{text-align:left;font-weight:500;color:var(--ink2);padding:11px 8px 11px 0;white-space:nowrap}
.tbl td{padding:11px 8px;border-top:1px solid var(--line);white-space:nowrap}
.tbl tbody tr:first-child td,.tbl tbody tr:first-child th{border-top:0}
.tbl.usage td,.tbl.usage th{padding:13px 8px}
.tbl.usage td{text-align:right}
.tbl.usage thead th:not(:first-child){text-align:right}
.tbl.defs th,.tbl.defs td{padding:12px 14px;vertical-align:top}
.tbl.defs tbody th{font-weight:700;width:200px}
.tbl.defs td:last-child{color:var(--muted);width:280px}
.pro{padding:12px 0;border-top:1px solid var(--line)}
.pro:first-of-type{border-top:0}
.pro-h{display:flex;align-items:center;gap:10px}
.pro-h span:not(.chip){color:var(--muted);font-size:13px}
.chip{margin-left:auto;font-size:12px;font-weight:700;padding:3px 11px;border-radius:999px}
.chip.ok{background:#CCFBF1;color:var(--teal-d)}
.chip.no{background:var(--amber-l);color:#C2410C}
.pro-b{display:grid;grid-template-columns:1fr 60px;gap:12px;align-items:center;margin-top:8px}
.pro-m{font-size:12px;color:var(--muted);margin-top:4px}

/* ---------- forks ---------- */
.forks{align-items:start}
.fk-h{display:flex;align-items:center;gap:12px}
.fk-code{background:var(--ink);color:#fff;font-weight:800;font-size:12px;padding:3px 9px;border-radius:7px}
.segc{display:flex;flex-wrap:wrap;gap:6px;background:#F1F4F8;border-radius:12px;padding:5px;margin:16px 0}
.segc button{font:inherit;font-size:12.5px;font-weight:600;border:0;background:transparent;color:var(--ink2);padding:7px 12px;border-radius:9px;cursor:pointer;transition:.15s}
.segc button:hover{background:#fff8}
.segc button.on{background:#fff;color:var(--ink);box-shadow:0 1px 4px #0B122022}
.fk-body{display:grid;grid-template-columns:200px 1fr;gap:20px;align-items:center}
.fk-v{font-size:38px;font-weight:800;letter-spacing:-.03em;line-height:1.1;color:var(--teal-d);transition:color .2s}
.fork.alt .fk-v{color:var(--amber)}
.fk-m{font-size:12px;color:var(--muted);margin-bottom:8px}
.fork.alt .fk-bar{background:var(--amber)!important}
.fk-badge{display:inline-block;margin-top:8px;font-size:11px;font-weight:700;color:var(--teal-d);background:#CCFBF1;border-radius:999px;padding:2px 9px}
.fork.alt .fk-badge{color:#C2410C;background:var(--amber-l)}
.fk-note{font-size:13.5px;color:var(--ink2);line-height:1.6}

/* ---------- charts ---------- */
svg.chart{width:100%;height:auto;display:block;overflow:visible}
svg .ax{font-size:12px;fill:#8A97AA}
svg .grid{stroke:#EDF1F5}
svg .cell{transition:opacity .15s}
svg .cell:hover{opacity:.75;stroke:#0B1220;stroke-width:1.5}
svg [data-tip]{cursor:default}
.draw{stroke-dasharray:1;stroke-dashoffset:1}
.page.on .draw,body.print .draw{animation:draw 1.2s ease forwards}
@keyframes draw{to{stroke-dashoffset:0}}

#tip{position:fixed;pointer-events:none;background:var(--ink);color:#fff;font-size:12.5px;padding:7px 11px;border-radius:9px;box-shadow:0 8px 24px #0B122040;opacity:0;transition:opacity .1s;z-index:9;white-space:nowrap}

/* ---------- print mode: mọi trang xếp liền nhau ---------- */
body.print .side{display:none}
body.print main{margin:0 auto;max-width:1400px;padding:36px 40px}
body.print .page{display:block;animation:none;margin-bottom:56px}
body.print .page+.page{border-top:2px dashed #CBD5E1;padding-top:40px}
body.print .fill,body.print .draw{transition:none;animation:none;stroke-dashoffset:0}
body.print .k-go{display:none}
</style>
</head>
<body>
<aside class="side">
  <div class="brand"><div class="logo">P</div><div><b>Preclass Metrics</b><small>Nhóm hehe · Lab 20</small></div></div>
  <nav class="nav">%%NAV%%</nav>
  <div class="side-foot"><b>Data đến 30/11/2026</b><br>Đã lọc 80 tài khoản dev, coach, không ghi nhóm, UAT<br>Cửa sổ chính 06/10–30/11 · N = 588</div>
</aside>
<main>%%PAGES%%</main>
<div id="tip"></div>
<script>
const pages=[...document.querySelectorAll('.page')];
function show(id){
  pages.forEach(p=>p.classList.toggle('on',p.id===id));
  document.querySelectorAll('.nav a').forEach(a=>a.classList.toggle('on',a.dataset.p===id));
  window.scrollTo(0,0);
}
function route(){const id=(location.hash||'#tong-quan').slice(1);show(document.getElementById(id)?id:'tong-quan');}
if(new URLSearchParams(location.search).has('print')){document.body.classList.add('print')}
else{window.addEventListener('hashchange',route);route();}

const tip=document.getElementById('tip');
document.addEventListener('mousemove',e=>{
  const t=e.target.closest('[data-tip]');
  if(!t){tip.style.opacity=0;return}
  tip.innerHTML=t.dataset.tip;tip.style.opacity=1;
  const x=Math.min(e.clientX+14,innerWidth-tip.offsetWidth-10);
  tip.style.left=x+'px';tip.style.top=(e.clientY+16)+'px';
});

document.querySelectorAll('.fork').forEach(f=>{
  const opts=JSON.parse(f.dataset.opts);
  const btns=f.querySelectorAll('.segc button');
  btns.forEach(b=>b.addEventListener('click',()=>{
    const o=opts[+b.dataset.i];
    btns.forEach(x=>x.classList.toggle('on',x===b));
    f.querySelector('.fk-v').textContent=o.v;
    f.querySelector('.fk-note').textContent=o.n;
    f.querySelector('.fk-bar').style.setProperty('--w',o.p+'%');
    f.querySelector('.fk-badge').textContent=o.c?'Phương án nhóm chọn':'Phương án nhóm bỏ';
    f.classList.toggle('alt',!o.c);
  }));
});
</script>
</body>
</html>"""


def screenshot():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright chưa cài: bỏ qua bước xuất PNG")
        return
    with sync_playwright() as p:
        browser = p.chromium.launch()
        pg = browser.new_page(viewport={"width": 1480, "height": 900}, device_scale_factor=2)
        pg.goto((OUT / "dashboard.html").as_uri() + "?print=1")
        pg.wait_for_load_state("networkidle")
        pg.wait_for_timeout(600)
        pg.screenshot(path=str(OUT / "dashboard.png"), full_page=True)
        browser.close()
    print("wrote", OUT / "dashboard.png")


if __name__ == "__main__":
    build()
    if "--no-png" not in sys.argv:
        screenshot()
