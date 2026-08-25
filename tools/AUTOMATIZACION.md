# Automatización total (Power BI Service → web, sin PC ni .pbix)

Cuando esto quede configurado, una **GitHub Action** lee tu modelo publicado en
Power BI todos los días y actualiza la web sola. Ya está probado que los datos
salen **idénticos** a los del `.pbix`.

Tú solo haces esta configuración **una vez**. Son 6 pasos.

---

## 1. Registrar una aplicación en Azure (Entra ID)
1. Entra a https://portal.azure.com → **Microsoft Entra ID** → **App registrations** → **New registration**.
2. Nombre: `dashboard-tsales-reader`. Deja el resto por defecto → **Register**.
3. Copia y guarda:
   - **Application (client) ID**  → será `PBI_CLIENT_ID`
   - **Directory (tenant) ID**    → será `PBI_TENANT_ID`
4. Menú **Certificates & secrets** → **New client secret** → descripción y expiración
   (ej. 24 meses) → **Add**. Copia **el Value** (solo se ve una vez) → será `PBI_CLIENT_SECRET`.

## 2. Permitir que apps usen la API de Power BI
1. Entra a https://app.powerbi.com → ⚙️ **Configuración** → **Portal de administración**
   → **Configuración del inquilino** (Tenant settings).
2. Activa (recomendado: acótalo a un grupo de seguridad que contenga la app):
   - **"Los service principals pueden usar las API de Power BI"**
   - **"API REST de Dataset Execute Queries"**

## 3. Dar acceso de la app al workspace
1. En https://app.powerbi.com abre **tu workspace** (el que contiene el informe).
2. **Administrar acceso** → **Agregar personas o grupos** → escribe el nombre de la
   app (`dashboard-tsales-reader`) → rol **Member** (Miembro) → **Agregar**.
   > "Member" asegura permiso de *Build* sobre el dataset, necesario para consultar.

## 4. Obtener Workspace ID y Dataset ID
Abre el dataset en el servicio; la URL tiene esta forma:

    https://app.powerbi.com/groups/<WORKSPACE_ID>/datasets/<DATASET_ID>/details

- `<WORKSPACE_ID>` → `PBI_WORKSPACE_ID`
- `<DATASET_ID>`  → `PBI_DATASET_ID`

> Valores detectados dentro de tu `.pbix` (confírmalos con la URL de arriba):
> - Dataset ID:   `7c80bd66-f1c1-48a9-a41f-26f885984adf`
> - Workspace ID: `2f20893c-ca47-4f11-8ccc-c12e2e58e5cc`

## 5. Guardar los secretos en GitHub
En el repo: **Settings → Secrets and variables → Actions → New repository secret**.
Crea estos 5 (nombre exacto):

| Nombre               | Valor                              |
|----------------------|------------------------------------|
| `PBI_TENANT_ID`      | Directory (tenant) ID              |
| `PBI_CLIENT_ID`      | Application (client) ID            |
| `PBI_CLIENT_SECRET`  | el Value del secreto               |
| `PBI_WORKSPACE_ID`   | Workspace ID                       |
| `PBI_DATASET_ID`     | Dataset ID                         |

## 6. Probar
En el repo: pestaña **Actions** → **"Refrescar datos desde Power BI"** → **Run workflow**.
Si todo está bien, actualiza `index.html` y la web queda al día en ~1 min:
https://rodricontre.github.io/DashboardT-sales/

Desde ahí corre **solo** todos los días (horario en `.github/workflows/refresh-data.yml`,
línea `cron`; ahora está ~08:00 Chile). Puedes cambiar la frecuencia editando esa línea.

---

### Notas
- El secreto de la app **caduca** (lo que hayas elegido en el paso 1.4). Cuando
  se acerque la fecha, crea uno nuevo y actualiza `PBI_CLIENT_SECRET`.
- Esto **no** reemplaza la actualización programada del dataset en Power BI: esa
  sigue trayendo los datos de SharePoint. La Action solo copia esos datos a la web.
- Las credenciales viven en **tus GitHub Secrets**, no en ningún otro lado.
