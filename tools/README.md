# Actualizar el dashboard desde Power BI (.pbix)

La página (`index.html`) es **estática**: los datos van incrustados dentro del
archivo. No está conectada en vivo al Power BI, así que para reflejar datos
nuevos hay que regenerarla desde un `.pbix` y volver a subir.

## Pasos (1 vez por actualización)

1. En Power BI Desktop, refresca los datos y **guarda** el `.pbix`.
2. Instala las dependencias (solo la primera vez). Usa **Python 3.13**
   (3.14 aún no es compatible con `xpress9`, la librería que lee el `.pbix`):

   ```bash
   py -3.13 -m pip install pbixray pandas
   ```

3. Genera e inyecta los datos en la página:

   ```bash
   python tools/generate_data.py "RUTA/A/INFORME T-SALES.pbix"
   ```

   - Usa `--check` para ver un resumen sin escribir nada.
   - `--index otra.html` si el archivo tiene otro nombre.

4. Sube los cambios (GitHub Pages republica solo en ~1 min):

   ```bash
   git add index.html
   git commit -m "Actualizar datos del dashboard"
   git push origin main
   ```

La página quedará actualizada en:
https://rodricontre.github.io/DashboardT-sales/

## Opción fácil: doble clic (`actualizar.bat`, Windows)

En vez de escribir comandos, puedes usar **`tools/actualizar.bat`**:

1. **Una sola vez:** instala Python (marcando "Add Python to PATH"), corre
   `pip install pbixray pandas`, y edita dentro del `.bat` la línea `set "PBIX=..."`
   con la ruta de tu archivo `.pbix`.
2. Cada vez que quieras actualizar: refresca y guarda en Power BI, y haz
   **doble clic** en `actualizar.bat`. Genera, sube a GitHub y publica solo.

Así **no tienes que subir el `.pbix` a nadie**: todo corre en tu PC.

## Qué hace el script

Lee del `.pbix` (con `pbixray`) las tablas:

- **Consulta1** → ingresos/GIT (`c1`)
- **Consulta2** → cotizaciones (`c2`)
- **Consulta3** → recorrido/llamadas (`c3`, agrupado por fecha+asesor+rut,
  sumando `OBSERVACION AUX`)
- **Dim Ejecutivos**, **Fecha Mes** → ejecutivos, supervisores y meses

y reemplaza la línea `window.DASHBOARD_DATA = {...};` de `index.html`.

El "corte" por defecto es la fecha de hoy; dentro del dashboard puedes cambiarlo
con el filtro **"Fecha corte (día)"** para ver cualquier día del mes.

> Nota: las metas (venta/levantamiento/recorrido) están fijas en el script
> (`METAS`). Si cambian, edítalas en `tools/generate_data.py`.
