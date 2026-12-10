# Despliegue en EC2 (Linux)

1. Crear y activar un entorno virtual; actualizar pip e instalar dependencias:
   `python -m pip install --upgrade pip`
   `pip install -r requirements.txt`
2. Crear `.env` en la raíz del proyecto. No subirlo al repositorio. Configurar, como mínimo:

   ```dotenv
   DJANGO_SECRET_KEY=<clave-aleatoria-segura>
   DJANGO_DEBUG=False
   DJANGO_ALLOWED_HOSTS=<dns-publico-ec2>,<dominio>
   CSRF_TRUSTED_ORIGINS=https://<dns-publico-ec2>,https://<dominio>
   SECURE_SSL_REDIRECT=True
   SECURE_HSTS_SECONDS=0
   DB_NAME=<base-de-datos>
   DB_USER=<usuario>
   DB_PASSWORD=<clave>
   DB_HOST=<host-de-base-de-datos>
   DB_PORT=3306
   MEDIA_ROOT=/var/www/evaU2/media
   STATIC_ROOT=/var/www/evaU2/staticfiles
   ```

   Reemplazar los valores de ejemplo por los de la instancia. `DJANGO_ALLOWED_HOSTS` acepta nombres separados por comas; `CSRF_TRUSTED_ORIGINS` requiere el esquema (`https://`). Habilitar `SECURE_SSL_REDIRECT` solo cuando HTTPS esté configurado en Nginx. Después de verificar que todo el sitio funciona únicamente por HTTPS, se puede establecer `SECURE_HSTS_SECONDS=31536000`.
3. Montar almacenamiento persistente para media, crear `MEDIA_ROOT` y copiar allí la imagen por defecto del proyecto, conservando la ruta `images/repuestos/bujias.png`. Nginx debe poder leer esa carpeta y Django escribir en ella.
4. Aplicar migraciones y recopilar estáticos:
   `python manage.py migrate`
   `python manage.py collectstatic --noinput`
5. Ejecutar Gunicorn detrás de Nginx, por ejemplo:
   `gunicorn config.wsgi:application --bind 127.0.0.1:8000`
   Configurar Gunicorn como servicio systemd para que se inicie al reiniciar la instancia.
6. Configurar Nginx para enviar las solicitudes de la aplicación a `127.0.0.1:8000`, y servir `/static/` desde `/var/www/evaU2/staticfiles/` y `/media/` desde `/var/www/evaU2/media/`. Reenviar `Host`, `X-Forwarded-For` y `X-Forwarded-Proto`.
7. En el grupo de seguridad, permitir tráfico web HTTPS (y HTTP si Nginx lo redirige a HTTPS). No exponer el puerto de Gunicorn; restringir el acceso a la base de datos a la instancia de la aplicación.

SETUP DE ROLES Y PERMISOS:

1. Utilizar `python manage.py crear_grupos` para crear automáticamente los grupos del proyecto (Administrador, supervisor, empleado). Aplicar las migraciones pendientes con `python manage.py migrate`.
2. Crear un usuario inicial desde la consola y asignarlo al grupo Administrador.
3. Utilizar el superusuario del proyecto para ingresar a Django Admin y asignar todos los permisos al grupo administrador, designar permisos a los grupos supervisor y empleado también. 
4. Con el usuario administrador, ingresar al proyecto con las credenciales y crear los otros usuarios en el mantenedor de usuarios.

