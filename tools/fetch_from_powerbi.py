#!/usr/bin/env python3
"""
Lee las tablas del modelo publicado en el servicio de Power BI (via la API REST
`executeQueries`, con un service principal) y regenera window.DASHBOARD_DATA en
index.html. Pensado para correr en la GitHub Action (sin PC, sin .pbix).

Variables de entorno requeridas (se guardan como GitHub Secrets):
    PBI_TENANT_ID       ID del inquilino (Directory/tenant) de Azure AD
    PBI_CLIENT_ID       Application (client) ID de la app registrada
    PBI_CLIENT_SECRET   Secreto de la app registrada
    PBI_WORKSPACE_ID    ID del workspace (group) en Power BI
    PBI_DATASET_ID      ID del dataset/semantic model

Uso:  python tools/fetch_from_powerbi.py [--index index.html]
Requisitos:  pip install requests pandas
"""
import os, sys, argparse
import requests
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_data import build_from_frames, inject

AUTH = "https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"
SCOPE = "https://analysis.windows.net/powerbi/api/.default"
API = "https://api.powerbi.com/v1.0/myorg/groups/{ws}/datasets/{ds}/executeQueries"

# Columnas que necesita build_from_frames, por tabla (nombre exacto del modelo).
COLS = {
    "Consulta1": ["FECHA INGRESO", "NAV CONTRATO (T-SALES)", "ESTADO",
                  "Mes Seguimiento", "PRODUCTO ", "SUPERVISOR", "Asesor Corto"],
    "Consulta2": ["FECHA DE CREACION", "NAV", "ETAPA", "SUPERVISOR", "ASESOR"],
    "Consulta3": ["FECHA CONTACTO", "ASESOR", "SUPERVISOR", "RUT", "OBSERVACION AUX"],
    "Dim Ejecutivos": ["ASESOR", "SUPERVISOR", "Asesor Nombre"],
    "Fecha Mes": ["Mes Seguimiento", "NumMes", "Anio", "Fecha Referencia", "Orden"],
}


def token(tenant, cid, secret):
    r = requests.post(AUTH.format(tenant=tenant), data={
        "grant_type": "client_credentials", "client_id": cid,
        "client_secret": secret, "scope": SCOPE}, timeout=60)
    r.raise_for_status()
    return r.json()["access_token"]


def _dax(table, cols):
    """EVALUATE SELECTCOLUMNS('Tabla', "Col", 'Tabla'[Col], ...)"""
    pairs = ", ".join(f'"{c}", \'{table}\'[{c}]' for c in cols)
    return f"EVALUATE SELECTCOLUMNS('{table}', {pairs})"


def query(tok, ws, ds, table, cols):
    body = {"queries": [{"query": _dax(table, cols)}],
            "serializerSettings": {"includeNulls": True}}
    r = requests.post(API.format(ws=ws, ds=ds), json=body, timeout=180,
                      headers={"Authorization": f"Bearer {tok}"})
    if r.status_code != 200:
        raise SystemExit(f"executeQueries fallo para '{table}': "
                         f"{r.status_code} {r.text[:500]}")
    rows = r.json()["results"][0]["tables"][0]["rows"]
    df = pd.DataFrame(rows)
    # las claves llegan como "Tabla[Col]" o "[Col]"; dejamos solo "Col".
    ren = {}
    for c in df.columns:
        name = c[c.index("[") + 1:] if "[" in c else c
        ren[c] = name[:-1] if name.endswith("]") else name
    df = df.rename(columns=ren)
    # asegurar todas las columnas pedidas (por si una viene vacia)
    for col in cols:
        if col not in df.columns:
            df[col] = pd.NA
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default="index.html")
    a = ap.parse_args()

    env = {k: os.environ.get(k) for k in
           ["PBI_TENANT_ID", "PBI_CLIENT_ID", "PBI_CLIENT_SECRET",
            "PBI_WORKSPACE_ID", "PBI_DATASET_ID"]}
    missing = [k for k, v in env.items() if not v]
    if missing:
        # Todavia no configurado: salir en verde (no-op) para no generar fallos.
        print("Secretos de Power BI aun no configurados (" + ", ".join(missing) +
              "). Nada que hacer. Configura los GitHub Secrets para activarlo.")
        return

    tok = token(env["PBI_TENANT_ID"], env["PBI_CLIENT_ID"], env["PBI_CLIENT_SECRET"])
    ws, ds = env["PBI_WORKSPACE_ID"], env["PBI_DATASET_ID"]

    tbl = {t: query(tok, ws, ds, t, cols) for t, cols in COLS.items()}
    print("Filas leidas:", {t: len(df) for t, df in tbl.items()})

    data = build_from_frames(
        c1=tbl["Consulta1"], c2=tbl["Consulta2"], c3=tbl["Consulta3"],
        dim=tbl["Dim Ejecutivos"], fmes=tbl["Fecha Mes"],
        source="Power BI Service (executeQueries) -> SharePoint")

    print("Resumen:", data["meta"]["today"], data["meta"]["dataMax"],
          "| c1/c2/c3:", len(data["c1"]), len(data["c2"]), len(data["c3"]))
    n = inject(data, a.index)
    print(f"OK -> {a.index} actualizado (linea {n}).")


if __name__ == "__main__":
    main()
