# Biocom en Ubuntu con Gunicorn y Nginx

El destino previsto es `biomom-giga` (`172.17.1.22`), con el usuario `server3`. Los archivos de esta carpeta asumen un checkout de Biocom en `/srv/biocom` y el dominio provisional `biocom.udes.edu.co`. Si cambia el dominio, actualiza `ALLOWED_HOSTS` y ambos archivos de sitio antes de instalarlos. Nginx recibe HTTP y HTTPS en los puertos 80 y 443, sirve los archivos estáticos y pasa las peticiones dinámicas a Gunicorn en `127.0.0.1:8001`. Gunicorn ejecuta Django con un solo proceso de trabajo para el arranque con SQLite. `systemd` inicia Biocom después de reiniciar Ubuntu y vuelve a levantarlo si el proceso falla. El puerto 8000 corresponde a Perasarc.

## Preparar la aplicación

Antes de instalar, confirma en el servidor que `8001` está libre y que los sitios activos no declaran el mismo `server_name`. `nginx -T` imprime la configuración y requiere acceso administrativo.

```bash
sudo ss -ltnp '( sport = :80 or sport = :443 or sport = :8000 or sport = :8001 )'
sudo nginx -t
sudo nginx -T 2>&1 | grep -E 'listen |server_name '
python3.12 --version
```

Prepara el checkout en `/srv/biocom` con acceso de escritura para `server3`. En una instalación nueva, clona con `git clone https://github.com/xKQAx/biologiacomputacional.git /srv/biocom`. Si ya existe el checkout, entra en `/srv/biocom`, confirma que estás en `main` y usa `git pull --ff-only origin main`. Si Git pide una contraseña por HTTPS, usa el [token de acceso descrito en el README](../README.md#token-de-acceso-a-github).

Si se usa otra ruta, ajústala en `biocom.service` y `biocom.locations.conf`. Nginx necesita permisos de lectura de `staticfiles/` y `profesionales/media/` y de paso por sus directorios padre. El usuario de Nginx solo necesita acceso a los recursos que publica.

Ejecuta este bloque desde el checkout con el usuario `server3`.

```bash
python3.12 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
(umask 077; cp -n .env.example .env)
chmod 600 .env
python -c 'import secrets; print(secrets.token_urlsafe(64))'
```

Escribe la clave generada en `SECRET_KEY` de `.env` y conserva la misma clave durante las actualizaciones. Deja `DATABASE_URL` vacía y asegúrate de que tampoco esté definida en el entorno del servicio. Django usará una sola base, `/srv/biocom/db.sqlite3`. Si ya tienes una copia autorizada con contenido, restaura la base y los medios siguiendo el procedimiento de respaldo del repositorio y luego aplica las migraciones pendientes. Si arrancas con una base limpia, crea en Ubuntu el administrador que usarás después de activar HTTPS. Las credenciales de prueba de Windows son para esa instalación local.

| Variable | Valor en el servidor |
| --- | --- |
| `DEBUG` | `false` |
| `SECRET_KEY` | Clave generada para este entorno |
| `ALLOWED_HOSTS` | `biocom.udes.edu.co` |
| `DATABASE_URL`, `DATABASE_SSL_REQUIRE` | Vacías para el arranque con SQLite |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | Valores del SMTP acordado |
| `CONTACT_EMAIL` | Buzón acordado para el formulario de contacto |
| `TRUST_LOCAL_PROXY` | `true` con esta configuración de Nginx |
| `SECURE_SSL_REDIRECT` | `false` para la prueba HTTP interna. Cámbiala a `true` al pasar a TLS. |
| `SECURE_HSTS_SECONDS` | `0` hasta verificar HTTPS y acordar la política de HSTS |

```bash
python manage.py check
python manage.py migrate
python manage.py createcachetable django_cache
```

Si falta un administrador en la base del servidor, créalo después de migrar.

```bash
python manage.py createsuperuser
```

Recoge los estáticos e instala el servicio.

```bash
python manage.py collectstatic --noinput
sudo install -m 644 deploy/biocom.service /etc/systemd/system/biocom.service
sudo systemctl daemon-reload
sudo systemctl enable --now biocom.service
sudo systemctl status biocom.service --no-pager
curl --fail --silent --show-error --output /dev/null -H 'Host: biocom.udes.edu.co' http://127.0.0.1:8001/
```

`django_cache` es una tabla de la misma base SQLite. Guarda el archivo de base y los medios en almacenamiento persistente y conserva respaldos fuera del servidor.

## Probar la ruta HTTP desde Ubuntu

La configuración inicial permite peticiones desde `127.0.0.1` para revisar la portada, los estáticos y los medios. Deja el inicio de sesión y los formularios para la prueba HTTPS, porque `DEBUG=false` activa las cookies seguras. Las pruebas con `--resolve` se pueden hacer antes de tener DNS. El proxy admite hasta 20 MiB por petición, incluidos todos los archivos del formulario.

```bash
sudo install -m 644 deploy/biocom.locations.conf /etc/nginx/snippets/biocom.locations.conf
sudo install -m 644 deploy/biocom-http.conf /etc/nginx/sites-available/biocom
sudo ln -s /etc/nginx/sites-available/biocom /etc/nginx/sites-enabled/biocom
sudo nginx -t && sudo systemctl reload nginx

curl -fsS -o /dev/null --resolve biocom.udes.edu.co:80:127.0.0.1 http://biocom.udes.edu.co/
curl -fsS -o /dev/null --resolve biocom.udes.edu.co:80:127.0.0.1 http://biocom.udes.edu.co/static/css/inicio.css
curl -fsS -o /dev/null --resolve biocom.udes.edu.co:80:127.0.0.1 http://biocom.udes.edu.co/profesionales/media/default.jpg
```

Si el enlace de `sites-enabled` ya existe, comprueba primero con `readlink` que apunta al archivo de Biocom. Para investigar errores, consulta `sudo journalctl -u biocom.service -n 100 --no-pager` y `/var/log/nginx/biocom.error.log`.

## Pasar a HTTPS

1. Confirma el nombre institucional. Comprueba con OpenSSL la vigencia, el SAN, la correspondencia de las claves públicas del certificado y de la clave, y la cadena institucional. El archivo `fullchain.crt` debe empezar con el certificado del sitio y continuar con los intermediarios en orden. Guarda la clave privada como `root:root` con permisos `600` en la ruta que indica `biocom-https.conf`.
2. Sustituye el archivo de **Biocom** por la variante TLS. Valida la configuración antes de recargar.

   ```bash
   sudo cp /etc/nginx/sites-available/biocom /etc/nginx/sites-available/biocom.http-backup
   sudo install -m 644 deploy/biocom-https.conf /etc/nginx/sites-available/biocom
   sudo nginx -t && sudo systemctl reload nginx
   curl -sSI --resolve biocom.udes.edu.co:80:172.17.1.22 http://biocom.udes.edu.co/
   curl -fsS -o /dev/null --resolve biocom.udes.edu.co:443:172.17.1.22 https://biocom.udes.edu.co/
   ```

3. Cambia `SECURE_SSL_REDIRECT` a `true` en `.env`, reinicia `biocom.service` y repite las pruebas anteriores. Comprueba el `301` a HTTPS, la portada, un CSS, un medio y el acceso al admin. Verifica los formularios y el correo con el buzón acordado. Ejecuta `./venv/bin/python manage.py check --deploy` y revisa sus avisos antes de publicar. Con HSTS en `0` el chequeo emitirá un aviso mientras se valida HTTPS.
4. Comprueba `sudo ufw status verbose` y coordina con Alexis el alcance autorizado de 80 y 443, además de DNS y el acceso externo. El puerto 8001 se queda en loopback. Comprueba también el sitio de Perasarc por su URL habitual antes y después de la recarga.

Si una validación de TLS falla, restaura `/etc/nginx/sites-available/biocom.http-backup` sobre el archivo de Biocom y ejecuta `sudo nginx -t && sudo systemctl reload nginx`. Si ya cambiaste `SECURE_SSL_REDIRECT`, devuelve el valor a `false` para la prueba interna y reinicia solo `biocom.service`. Antes de actualizar código o esquema, crea un respaldo verificable de la base y los medios según la guía del repositorio.
