# La Crónica Diaria: puesta en marcha (gratis, unos pasos una sola vez)

1. Crea una cuenta en https://github.com y activa la verificación en dos pasos.
2. Crea un repositorio nuevo, **público**, por ejemplo `periodico`.
3. Descomprime el ZIP. En el repositorio: "Add file" > "Upload files" y arrastra todos los archivos sueltos. Confirma con "Commit changes".
4. La carpeta `.github` suele estar oculta. Créala a mano: "Add file" > "Create new file", escribe como nombre `.github/workflows/actualizar.yml`, pega el contenido de ese archivo y confirma.
5. "Settings" > "Pages" > en "Source" elige **GitHub Actions**.
6. Pestaña "Actions" > "Actualizar noticias" > "Run workflow".
7. Cuando salga en verde, tu periódico estará en `https://TU_USUARIO.github.io/periodico/`.

## Avisos en el móvil con la web cerrada (opcional)
1. Instala la app **ntfy** (Android o iPhone).
2. Inventa un nombre de canal largo y difícil de adivinar y suscríbete a él en la app.
3. En GitHub: "Settings" > "Secrets and variables" > "Actions" > "New repository secret". Nombre `NTFY_TEMA`, valor: tu canal.

Solo se envían titulares destacados (dimisiones, atentados, última hora...). Puedes cambiar las palabras en `recopilar.py` (línea `URGENTE`).

## Cosas que debes saber
- Se actualiza cada 15 minutos aproximadamente; GitHub a veces se retrasa. No es al segundo.
- Los avisos del navegador solo llegan con la web abierta.
- El archivo por fechas empieza el día que lo pones en marcha (con hasta 3 días anteriores que aún estén en las fuentes).
- Las noticias de ayuntamientos y organismos vienen de un buscador: titular y enlace, sin resumen. No cubre absolutamente todo.
- La web es pública para quien conozca la dirección. No contiene datos tuyos.
- Si un medio aparece en "Fuentes sin respuesta", cambia o borra su dirección en `fuentes.json`.
- Si el repositorio pasa 60 días sin actividad, GitHub puede pausar las tareas; se reactivan desde "Actions".
