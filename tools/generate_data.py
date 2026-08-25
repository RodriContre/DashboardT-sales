#!/usr/bin/env python3
"""
Genera el bloque window.DASHBOARD_DATA del dashboard T-SALES a partir de un
archivo .pbix (Power BI) y lo inyecta dentro de index.html.

Uso:
    python tools/generate_data.py RUTA_AL_PBIX [--index index.html] [--check]

- Lee las tablas Consulta1/2/3, Dim Ejecutivos, Fecha Mes y Equivalente Nombres
  con pbixray (VertiPaq), reconstruye exactamente la estructura de datos que
  usa el dashboard y reemplaza la linea `window.DASHBOARD_DATA = {...};`.
- Con --check no escribe nada: solo imprime un resumen (fechas maximas, filas).

Requisitos:  pip install pbixray pandas
"""
import sys, os, json, argparse, datetime as dt
import pandas as pd
from pbixray import PBIXRay

# --- Constantes de negocio (metas y orden de etapas) ---
METAS = {
    "ejecutivo":  {"venta": 300,  "lev": 60,  "rec": 3000},
    "supervisor": {"venta": 1400, "lev": 480, "rec": 24000},
    "canal":      {"venta": 4800, "lev": 960, "rec": 48000},
    "refVenta": 300, "refLev": 60,
}
ETAPA_ORDER = [
    "F5 - DEFINICION DE NECESIDAD", "F4 - DISEÑO DE LA SOLUCION",
    "F3 - NEGOCIACION", "F2 - GESTION DE CONTRATOS", "F1 - GANADA",
    "F1 - CANCELADA", "Sin etapa",
]
MESES_ES = ["", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
            "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]


def _date(col):
    """Serie -> 'YYYY-MM-DD' (o None si NaT)."""
    s = pd.to_datetime(col, errors="coerce").dt.strftime("%Y-%m-%d")
    return [v if isinstance(v, str) else None for v in s]


def _str(col, na):
    """Serie -> texto; los nulos se reemplazan por `na`."""
    return col.astype("string").fillna(na)


def _num(col):
    return pd.to_numeric(col, errors="coerce").fillna(0.0)


def build(pbix_path):
    """Lee las tablas desde un .pbix (pbixray) y arma el dict de datos."""
    m = PBIXRay(pbix_path)
    return build_from_frames(
        c1=m.get_table("Consulta1"), c2=m.get_table("Consulta2"),
        c3=m.get_table("Consulta3"), dim=m.get_table("Dim Ejecutivos"),
        fmes=m.get_table("Fecha Mes"),
        source=f".pbix ({os.path.basename(pbix_path)}) -> SharePoint")


def build_from_frames(c1, c2, c3, dim, fmes, source):
    """Arma el dict window.DASHBOARD_DATA a partir de DataFrames con las mismas
    columnas del modelo Power BI (sirve para el .pbix y para la API del servicio)."""
    # ---- Consulta1 (ingresos / GIT) ----
    C1 = pd.DataFrame({
        "fi":   _date(c1["FECHA INGRESO"]),
        "nav":  _num(c1["NAV CONTRATO (T-SALES)"]),
        "est":  _str(c1["ESTADO"], ""),
        "mes":  _str(c1["Mes Seguimiento"], ""),
        "prod": _str(c1["PRODUCTO "], ""),          # ojo: la columna trae espacio final
        "sup":  _str(c1["SUPERVISOR"], "<NA>"),
        "ase":  _str(c1["Asesor Corto"], "<NA>"),   # nombre corto ya resuelto
    })
    c1_rows = [dict(fi=r.fi, nav=float(r.nav), est=r.est, mes=r.mes,
                    prod=r.prod, sup=r.sup, ase=r.ase) for r in C1.itertuples()]

    # ---- Consulta2 (cotizaciones) ----
    C2 = pd.DataFrame({
        "fc":  _date(c2["FECHA DE CREACION"]),
        "nav": _num(c2["NAV"]),
        "et":  _str(c2["ETAPA"], ""),
        "sup": _str(c2["SUPERVISOR"], "<NA>"),
        "ase": _str(c2["ASESOR"], "<NA>"),
    })
    c2_rows = [dict(fc=r.fc, nav=float(r.nav), et=r.et, sup=r.sup, ase=r.ase)
               for r in C2.itertuples()]

    # ---- Consulta3 (recorrido / llamadas): agrupado, o = suma de OBSERVACION AUX ----
    g = pd.DataFrame({
        "d":   _date(c3["FECHA CONTACTO"]),
        "ase": _str(c3["ASESOR"], "<NA>"),
        "sup": _str(c3["SUPERVISOR"], "<NA>"),
        "rut": _str(c3["RUT"], "<NA>"),
        "aux": pd.to_numeric(c3["OBSERVACION AUX"], errors="coerce").fillna(0).astype(int),
    })
    grp = (g.groupby(["d", "ase", "sup", "rut"], dropna=False)["aux"]
             .sum().reset_index())
    c3_rows = [dict(d=(None if pd.isna(r.d) else r.d), ase=r.ase, sup=r.sup,
                    rut=r.rut, o=int(r.aux)) for r in grp.itertuples()]

    # ---- Dimensiones ----
    months = [dict(label=r["Mes Seguimiento"], num=int(r["NumMes"]),
                   year=int(r["Anio"]),
                   ref=pd.to_datetime(r["Fecha Referencia"]).strftime("%Y-%m-%d"))
              for _, r in fmes.sort_values("Orden").iterrows()]

    supervisors = sorted(dim["SUPERVISOR"].astype("string").dropna().unique().tolist())
    asesores = sorted(
        [dict(name=r["ASESOR"], nombre=r["Asesor Nombre"], sup=r["SUPERVISOR"])
         for _, r in dim.iterrows()],
        key=lambda a: a["name"])

    # ---- meta ----
    def maxd(rows, k):
        ds = [x[k] for x in rows if isinstance(x[k], str) and x[k]]
        return max(ds) if ds else None
    today = dt.date.today().strftime("%Y-%m-%d")
    # mes por defecto = mes cuyo (year,num) contiene a hoy; si no existe, el ultimo
    y, mo = int(today[:4]), int(today[5:7])
    default_month = next((x["label"] for x in months if x["year"] == y and x["num"] == mo),
                         months[-1]["label"])
    meta = {
        "generated": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "today": today,
        "source": source,
        "dataMax": {"consulta1": maxd(c1_rows, "fi"),
                    "consulta2": maxd(c2_rows, "fc"),
                    "consulta3": maxd(c3_rows, "d")},
        "rows": {"consulta1": len(c1), "consulta2": len(c2), "consulta3": len(c3)},
    }

    return {
        "meta": meta, "months": months, "supervisors": supervisors,
        "asesores": asesores, "metas": METAS, "etapaOrder": ETAPA_ORDER,
        "defaultMonth": default_month, "c1": c1_rows, "c2": c2_rows, "c3": c3_rows,
    }


def inject(data, index_path):
    with open(index_path, encoding="utf-8") as f:
        lines = f.readlines()
    payload = "window.DASHBOARD_DATA = " + json.dumps(data, ensure_ascii=False) + ";"
    hit = None
    for k, ln in enumerate(lines):
        if "window.DASHBOARD_DATA" in ln and "=" in ln:
            hit = k
            break
    if hit is None:
        raise SystemExit("No se encontro la linea window.DASHBOARD_DATA en " + index_path)
    lines[hit] = payload + "\n"
    with open(index_path, "w", encoding="utf-8") as f:
        f.writelines(lines)
    return hit + 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pbix")
    ap.add_argument("--index", default="index.html")
    ap.add_argument("--check", action="store_true", help="solo resumen, no escribe")
    a = ap.parse_args()
    data = build(a.pbix)
    print("Resumen datos generados:")
    print("  fecha corte (today):", data["meta"]["today"])
    print("  dataMax:", data["meta"]["dataMax"])
    print("  filas crudas:", data["meta"]["rows"])
    print("  c1:", len(data["c1"]), "| c2:", len(data["c2"]), "| c3:", len(data["c3"]))
    print("  asesores:", len(data["asesores"]), "| meses:", len(data["months"]))
    if a.check:
        return
    n = inject(data, a.index)
    print(f"OK -> {a.index} actualizado (linea {n}).")


if __name__ == "__main__":
    main()
