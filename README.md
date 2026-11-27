# Simulación del campo magnético giratorio (versión web)

App de Streamlit que muestra, de forma interactiva en el navegador:
- las corrientes trifásicas (ondas),
- el estator con los vectores de campo y B_neto,
- la tabla de los 13 instantes (0°–360° cada 30°),
- botones para invertir el giro (por estator o por líneas) y animar.

Toda la física y el dibujo vienen de `simulacion_campo_giratorio.py` y
`ondas_trifasicas.py` (los mismos archivos del proyecto original). `app.py`
solo reemplaza la ventana de matplotlib por controles de Streamlit, que sí
funcionan en un navegador.

## Probar en tu computadora

```bash
pip install -r requirements.txt
streamlit run app.py
```

Se abre `http://localhost:8501` en tu navegador.

## Subir a GitHub

1. Crea un repositorio nuevo en GitHub (botón "New repository"), por ejemplo
   `campo-giratorio-streamlit`. Puede ser público o privado (Streamlit Cloud
   gratis necesita que sea público, o que uses tu cuenta de GitHub conectada
   si es privado).
2. En esta carpeta:

   ```bash
   git init
   git add .
   git commit -m "Simulación del campo magnético giratorio (Streamlit)"
   git branch -M main
   git remote add origin https://github.com/TU-USUARIO/campo-giratorio-streamlit.git
   git push -u origin main
   ```

## Desplegar en Streamlit Community Cloud (gratis)

1. Entra a https://share.streamlit.io y conéctate con tu cuenta de GitHub.
2. Clic en "New app".
3. Elige el repositorio, la rama (`main`) y el archivo principal: `app.py`.
4. Clic en "Deploy". En 1–2 minutos te da una URL pública tipo
   `https://campo-giratorio-streamlit.streamlit.app` que puedes compartir.

Cada vez que hagas `git push` a `main`, la app se actualiza sola.
