#!/usr/bin/env python3
"""Assemble the GB settlement-period panel from the newline-delimited raw files and validate it."""
import collections, csv, json, statistics as st, datetime as dt

SRC = "/tmp/gb"
OUT_LOCAL = "/tmp/gb/gb_periods.csv"
OUT_VOL = "/workspace/gb/gb_periods.csv"

rows = {}


def key(r):
    return (r["settlementDate"], r["settlementPeriod"])


# ---- system prices
first_sys, last_sys, n_sys = None, None, 0
dup = 0
for line in open(f"{SRC}/sysprice.ndjson"):
    r = json.loads(line)
    k = key(r)
    n_sys += 1
    if k in rows:
        dup += 1
    rows[k] = {"startTime": r["startTime"], "sysSell": r["systemSellPrice"],
               "sysBuy": r["systemBuyPrice"], "netImbalanceVolume": r["netImbalanceVolume"],
               "priceDerivationCode": r["priceDerivationCode"]}
    d = r["settlementDate"]
    first_sys = d if first_sys is None or d < first_sys else first_sys
    last_sys = d if last_sys is None or d > last_sys else last_sys
print(f"system prices: {n_sys} rows, {first_sys} .. {last_sys}, duplicate keys {dup}")

# ---- market index
mid = collections.defaultdict(dict)
for line in open(f"{SRC}/mid.ndjson"):
    r = json.loads(line)
    mid[r["dataProvider"]][key(r)] = (r["price"], r["volume"])

for p, d in mid.items():
    ks = sorted(d)
    zero = sum(1 for v in d.values() if not v[1])
    print(f"MID {p}: {len(d)} periods, {ks[0][0]} .. {ks[-1][0]}, zero-volume share {zero/len(d):.4f}")

n_weighted = n_apxonly = n_zeroavg = 0
for k, r in rows.items():
    a = mid.get("APXMIDP", {}).get(k)
    n2 = mid.get("N2EXMIDP", {}).get(k)
    if a and a[1] > 0:
        if n2 and n2[1] > 0:
            tot = a[1] + n2[1]
            r["mid"] = (a[0] * a[1] + n2[0] * n2[1]) / tot
            n_weighted += 1
        else:
            r["mid"] = a[0]
            n_apxonly += 1
    elif a:
        r["mid"] = a[0]
        n_zeroavg += 1
    elif n2:
        r["mid"] = n2[0]
        n_zeroavg += 1
print(f"index construction: APX only {n_apxonly}, both providers volume-weighted {n_weighted}, "
      f"no traded volume (price carried as published) {n_zeroavg}")

# ---- wind forecast and actual: latest publication per period, summed over onshore + offshore
def wind(path, keyname, process_filter=None):
    cur = {}
    n = 0
    first = last = None
    skipped = collections.Counter()
    for line in open(path):
        r = json.loads(line)
        n += 1
        if r.get("businessType", "").lower() != "wind generation":
            skipped[r.get("businessType")] += 1
            continue
        if process_filter and r.get("processType") != process_filter:
            skipped[r.get("processType")] += 1
            continue
        k = key(r)
        pub = r["publishTime"]
        e = cur.get(k)
        if e is None or pub > e[0]:
            cur[k] = [pub, r["quantity"], {r.get("psrType")}]
        elif pub == e[0]:
            e[1] += r["quantity"]
            e[2].add(r.get("psrType"))
        d = r["settlementDate"]
        first = d if first is None or d < first else first
        last = d if last is None or d > last else last
    for k, (pub, qty, types) in cur.items():
        rows.setdefault(k, {})[keyname] = qty
        rows[k][keyname + "_pub"] = pub
        rows[k][keyname + "_types"] = "|".join(sorted(t for t in types if t))
    print(f"{keyname}: {n} raw rows, {len(cur)} periods, {first} .. {last}, skipped {dict(skipped)}")
    return cur


fc = wind(f"{SRC}/dgws.ndjson", "windFc", process_filter="Day ahead")
ac = wind(f"{SRC}/agws.ndjson", "windAct")

keys = sorted(rows)
cols = ["settlementDate", "settlementPeriod", "startTime", "sysSell", "sysBuy", "mid", "windFc",
        "windAct", "netImbalanceVolume", "priceDerivationCode", "windFc_pub", "windAct_pub",
        "windFc_types", "windAct_types"]
with open(OUT_LOCAL, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=cols)
    w.writeheader()
    for k in keys:
        r = rows[k]
        r["settlementDate"], r["settlementPeriod"] = k
        w.writerow({c: r.get(c) for c in cols})
print(f"\npanel rows: {len(keys)}, written to {OUT_LOCAL}")

# ---------- validation ----------
print("\n=== VALIDATION")
dates = sorted({k[0] for k in keys})
span = (dt.date.fromisoformat(dates[-1]) - dt.date.fromisoformat(dates[0])).days + 1
print(f"settlement dates {len(dates)} ({dates[0]} .. {dates[-1]}), calendar days {span}, "
      f"missing dates {span - len(dates)}")

per = collections.Counter()
for k in keys:
    per[k[0]] += 1
print("periods-per-date:", dict(sorted(collections.Counter(per.values()).items())))
odd = {d: n for d, n in per.items() if n not in (46, 48, 50)}
print(f"dates with unusual period counts: {len(odd)}", list(odd.items())[:8])

for y in range(2017, 2027):
    for d in (dt.date(y, 3, 25) + dt.timedelta(days=i) for i in range(8)):
        if d.isoformat() in per and per[d.isoformat()] != 48:
            print(f"  spring {d}: {per[d.isoformat()]} periods")
    for d in (dt.date(y, 10, 24) + dt.timedelta(days=i) for i in range(8)):
        if d.isoformat() in per and per[d.isoformat()] != 48:
            print(f"  autumn {d}: {per[d.isoformat()]} periods")

def miss(c):
    return sum(1 for k in keys if rows[k].get(c) is None)
print("missing values:")
for c in ("sysSell", "sysBuy", "mid", "windFc", "windAct"):
    print(f"  {c}: {miss(c)} ({100*miss(c)/len(keys):.2f}%)")

both = [k for k in keys if rows[k].get("windFc") is not None and rows[k].get("windAct") is not None]
print(f"periods with both forecast and actual wind: {len(both)}")

# gate check: forecast published before the settlement day began
late = 0
for k in both:
    pub = rows[k]["windFc_pub"]
    st_time = rows[k].get("startTime")
    if pub and st_time and pub >= st_time:
        late += 1
print(f"periods whose wind forecast was published at or after the period start: {late}")

# gap structure
missing_dates = []
d0 = dt.date.fromisoformat(dates[0]); d1 = dt.date.fromisoformat(dates[-1])
have = set(dates)
while d0 <= d1:
    if d0.isoformat() not in have:
        missing_dates.append(d0.isoformat())
    d0 += dt.timedelta(days=1)
print(f"missing dates: {len(missing_dates)}: {missing_dates[:20]}{' ...' if len(missing_dates)>20 else ''}")

# missing wind by year
by_year = collections.Counter()
tot_year = collections.Counter()
for k in keys:
    y = k[0][:4]
    tot_year[y] += 1
    if rows[k].get("windFc") is None:
        by_year[y] += 1
print("windFc missing by year:", {y: f"{by_year[y]}/{tot_year[y]}" for y in sorted(tot_year)})
by_year_mid = collections.Counter()
for k in keys:
    if rows[k].get("mid") is None:
        by_year_mid[k[0][:4]] += 1
print("mid missing by year:", dict(sorted(by_year_mid.items())))

# spread
sp = sorted(rows[k]["sysSell"] - rows[k]["mid"] for k in keys
            if rows[k].get("sysSell") is not None and rows[k].get("mid") is not None)

def q(p):
    return sp[int(p * (len(sp) - 1))]

print(f"\n=== SPREAD systemSellPrice - MID (GBP/MWh): n={len(sp)} mean={st.mean(sp):.2f} "
      f"sd={st.pstdev(sp):.2f}")
for p in (0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99):
    print(f"  p{int(p*100):02d}={q(p):.2f}")
print(f"  mean|spread|={sum(abs(v) for v in sp)/len(sp):.2f} "
      f"share|spread|<1={sum(1 for v in sp if abs(v)<1)/len(sp):.3f} "
      f"share==0={sum(1 for v in sp if v==0)/len(sp):.3f}")
