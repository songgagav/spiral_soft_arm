"""Join the OCC interference results with the product names from ocp_report.json
and write a readable interference summary."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
occ = json.loads((HERE / "occ_out" / "occ_report.json").read_text(encoding="utf-8"))
agent = json.loads((HERE / "ocp_report.json").read_text(encoding="utf-8"))
agent_files = {it["file"]: it for it in agent["files"]}

out = {}
for fname, v in occ.items():
    names = {}
    if fname in agent_files:
        for s in agent_files[fname].get("solids", []):
            names[s["index"]] = s.get("product")

    inter = v.get("interferences", [])
    rows = []
    for p in inter:
        i, j = p["i"], p["j"]
        rows.append({
            "solid_i": i, "solid_j": j,
            "component_i": names.get(i), "component_j": names.get(j),
            "common_volume_mm3": p["common_volume_mm3"],
            "volume_i_mm3": p.get("vol_i"), "volume_j_mm3": p.get("vol_j"),
        })
    rows.sort(key=lambda r: -r["common_volume_mm3"])

    # aggregate by component pair
    agg = {}
    for r in rows:
        key = (r["component_i"], r["component_j"])
        a = agg.setdefault(key, {"component_i": key[0], "component_j": key[1],
                                  "pairs": 0, "total_common_volume_mm3": 0.0,
                                  "max_common_volume_mm3": 0.0})
        a["pairs"] += 1
        a["total_common_volume_mm3"] += r["common_volume_mm3"]
        a["max_common_volume_mm3"] = max(a["max_common_volume_mm3"], r["common_volume_mm3"])
    agg_list = sorted(agg.values(), key=lambda d: -d["total_common_volume_mm3"])

    out[fname] = {
        "n_solids": v.get("n_solids"),
        "pairs_checked": v.get("interference_pairs_overlapping_bbox"),
        "boolean_failures": v.get("interference_boolean_failures"),
        "tolerance_mm3": v.get("interference_tolerance_mm3"),
        "n_interferences": len(rows),
        "total_interference_volume_mm3": sum(r["common_volume_mm3"] for r in rows),
        "interference_volume_pct_of_model": (100.0 * sum(r["common_volume_mm3"] for r in rows) / v["total_volume_mm3"]) if v.get("total_volume_mm3") else None,
        "by_component_pair": agg_list,
        "detail": rows,
    }
    print(f"{fname}: {len(rows)} interference(s) over {v.get('interference_pairs_overlapping_bbox')} checked pairs "
          f"(bool failures {v.get('interference_boolean_failures')})")

(HERE / "occ_out" / "interference_summary.json").write_text(
    json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
print("wrote", HERE / "occ_out" / "interference_summary.json")

# print the assembly's component-pair interference table
a = out.get("ascii_2.step")
if a:
    print("\n=== ascii_2.step interferences by component pair (top 30) ===")
    for r in a["by_component_pair"][:30]:
        print(f"  {r['component_i']}  <->  {r['component_j']}   pairs={r['pairs']}  "
              f"total={r['total_common_volume_mm3']:.2f} mm^3  max={r['max_common_volume_mm3']:.2f} mm^3")
