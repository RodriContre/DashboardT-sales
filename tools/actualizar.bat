@echo off
REM ============================================================
REM  Actualiza el dashboard T-SALES desde tu .pbix local
REM  y lo publica en GitHub Pages. Doble clic para ejecutar.
REM ------------------------------------------------------------
REM  ANTES DE USAR (una sola vez):
REM   1) Instala Python 3.13 (NO 3.14, aun no es compatible):
REM        https://www.python.org/downloads/release/python-3137/
REM      (marca "Add Python to PATH" al instalar)
REM   2) Instala dependencias:      py -3.13 -m pip install pbixray pandas
REM   3) Edita la linea PBIX de abajo con la ruta de tu archivo.
REM ============================================================

REM >>> EDITA ESTA RUTA con la ubicacion de tu .pbix <<<
set "PBIX=C:\Users\TU_USUARIO\Documents\INFORME T-SALES.pbix"

REM --- Ir a la carpeta del repositorio (carpeta padre de este .bat) ---
cd /d "%~dp0.."

echo.
echo === 1/3  Generando datos desde el .pbix ===
py -3.13 tools\generate_data.py "%PBIX%"
if errorlevel 1 (
  echo.
  echo [ERROR] No se pudo generar. Revisa la ruta del .pbix y que Python 3.13
  echo         este instalado ^(py -3.13 -m pip install pbixray pandas^).
  pause
  exit /b 1
)

echo.
echo === 2/3  Guardando cambios (git) ===
git add index.html
git commit -m "Actualizar datos del dashboard"
if errorlevel 1 (
  echo No hay cambios nuevos que subir. Todo ya estaba al dia.
  pause
  exit /b 0
)

echo.
echo === 3/3  Publicando en GitHub Pages ===
git push origin main
if errorlevel 1 (
  echo.
  echo [ERROR] Fallo el push. Revisa tu conexion o credenciales de git.
  pause
  exit /b 1
)

echo.
echo ============================================================
echo  LISTO. La web se actualizara en ~1 minuto:
echo  https://rodricontre.github.io/DashboardT-sales/
echo ============================================================
pause
