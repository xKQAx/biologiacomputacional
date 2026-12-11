# Laboratorio de Biología Computacional

Sitio web del laboratorio con Django, plantillas HTML, CSS y JavaScript. Incluye profesionales, investigación, servicios, contacto e identidad. Los recursos locales los sirve Django en desarrollo. El proyecto no requiere Node.js ni una compilación del frontend.

## Requisitos

- Python 3.12 con `venv` y `pip`.
- Ejecuta los comandos desde la raíz del repositorio, donde están `manage.py` y `.env.example`.

## Arranque en desarrollo

### 1. Crea y activa el entorno virtual

En Windows (PowerShell):

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
```

Si usas Python de Microsoft Store y no tienes `py`, crea el entorno con `python3.12 -m venv venv`. Si PowerShell bloquea `Activate.ps1`, puedes sustituir `python` por `.\venv\Scripts\python.exe` en los comandos siguientes.

En Ubuntu y macOS (Bash o Zsh):

```bash
python3.12 -m venv venv
source venv/bin/activate
```

### 2. Instala las dependencias y prepara `.env`

```bash
python -m pip install -r requirements.txt
```

Si todavía no existe `.env`, créalo con una clave de Django para esta instalación. En PowerShell:

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
    $biocomKey = python -c 'import secrets; print(secrets.token_urlsafe(64))'
    $biocomEnvPath = (Resolve-Path .env).Path
    $biocomEnv = [IO.File]::ReadAllText($biocomEnvPath).Replace('SECRET_KEY=', "SECRET_KEY=$biocomKey")
    [IO.File]::WriteAllText($biocomEnvPath, $biocomEnv)
}
```

En Ubuntu o macOS:

```bash
if [ ! -e .env ]; then
    (umask 077; cp .env.example .env)
    python -c 'from pathlib import Path; import secrets; p = Path(".env"); p.write_text(p.read_text(encoding="utf-8").replace("SECRET_KEY=", "SECRET_KEY=" + secrets.token_urlsafe(64)), encoding="utf-8")'
fi
```

### 3. Aplica las migraciones y crea un superadmin si hace falta

```bash
python manage.py check
python manage.py migrate
```

`migrate` crea `db.sqlite3` en una instalación nueva y aplica las migraciones pendientes si la base ya existe. Para recuperar contenido editorial existente, usa un respaldo autorizado.

Si la base todavía no tiene un superadmin que puedas usar, créalo con el comando interactivo:

```bash
python manage.py createsuperuser
```

### 4. Inicia el servidor

```bash
python manage.py runserver 127.0.0.1:8001
```

Abre la [portada local](http://127.0.0.1:8001/) o el [panel de administración](http://127.0.0.1:8001/admin/). Detén el servidor con `Ctrl+C`. Para las siguientes sesiones, vuelve a activar `venv` y ejecuta `runserver`.

Para correr las pruebas, usa `python manage.py test`. En Windows, `test --parallel` puede dejar copias temporales `default_*.sqlite3` si la ejecución se interrumpe. Puedes apartarlas cuando los procesos de prueba hayan terminado.

Si ya hay usuarios creados antes de la señal de perfil:

```bash
python manage.py create_profiles
```

## Token de acceso a GitHub

Si Git pide credenciales al clonar o actualizar por HTTPS, escribe tu usuario de GitHub y pega un token personal (*fine-grained PAT*) cuando solicite la contraseña. Para descargar Biocom en el servidor, limita el token a este repositorio con permiso de lectura de **Contents**. Pégalo en el prompt de Git y guárdalo fuera del repositorio y de `.env`. [Guía de tokens de GitHub](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)

Django inicia sesión con usuario o correo y contraseña. Los tokens de activación y recuperación se generan automáticamente y llegan en los enlaces del correo. El token de GitHub se usa solo para descargar o actualizar el código.

## Variables de entorno

Los comandos de arranque crean `.env` con una clave aleatoria si el archivo aún no existe. Está excluido de Git. `python-dotenv` carga el archivo al arrancar y conserva las variables ya definidas en el proceso. Si ya tienes un `.env`, revisa estos valores antes de usarlo en local.

| Variable | Valor local |
| --- | --- |
| `DEBUG` | `true` |
| `SECRET_KEY` | Una clave aleatoria local y persistente |
| `ALLOWED_HOSTS` | `127.0.0.1,localhost` |
| `DATABASE_URL` | Vacía para usar `db.sqlite3` |
| `EMAIL_HOST_USER` | Vacía para mostrar el correo de prueba en la consola |
| `SECURE_SSL_REDIRECT`, `TRUST_LOCAL_PROXY` | `false` |

Correo de activación (registro) y de contacto:

1. Con `DEBUG=true` y `EMAIL_HOST_USER` vacío, Django imprime en la terminal de `runserver` los correos de activación, recuperación y contacto. Puedes abrir el enlace de activación que aparezca en la terminal.
2. Para que llegue a Gmail: `EMAIL_HOST=smtp.gmail.com`, `EMAIL_PORT=587`, `EMAIL_USE_TLS=true`. `EMAIL_HOST_USER` es la cuenta remitente. `EMAIL_HOST_PASSWORD` no es la contraseña de inicio de sesión.
3. En esa cuenta, activa la verificación en dos pasos ([enlace](https://myaccount.google.com/signinoptions/two-step-verification)) y crea una contraseña de aplicación de 16 caracteres en [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords). Pégala sin espacios.
4. Guarda `.env` y reinicia `runserver`. Django solo lee `.env` al arrancar.
5. Si Google no ofrece contraseñas de aplicación (Workspace, menor de edad o 2FA avanzado), usa un SMTP transaccional como Brevo o Resend.

El formulario de contacto envía a `CONTACT_EMAIL` (por defecto `lab.biomol.udes@gmail.com`).

## Notas

- Con `DEBUG=true`, Django muestra su 404 técnico. Las plantillas `404.html` y `403.html` se usan cuando `DEBUG` está en `false`.
- `titulo_universitario` admite 120 caracteres (antes 30, insuficiente para un título real).
- No dejes secretos en el código. Rota cualquier contraseña que haya estado en el repositorio.

## Lista previa a producción

Para el equipo `172.17.1.22`, consulta la [guía de Gunicorn, Nginx y TLS](deploy/README.md). Incluye los archivos de configuración y las pruebas con el dominio previsto antes de cambiar DNS.

- Usa `DEBUG=false`, una `SECRET_KEY` nueva y `ALLOWED_HOSTS` con el dominio real.
- Termina el despliegue detrás de HTTPS; configura `SECURE_SSL_REDIRECT=true`. Activa HSTS (`SECURE_HSTS_SECONDS`) solo cuando HTTPS esté probado en todo el dominio.
- Conserva `db.sqlite3` y los archivos subidos en almacenamiento persistente y respáldalos fuera del servidor. La configuración inicial del `.22` usa una sola base SQLite.
- Configura el SMTP real y confirma que activación de cuentas, recuperación de contraseña y formulario de contacto llegan al buzón acordado.
- Con `DEBUG=false`, crea la tabla de caché compartida antes de abrir el sitio: `python manage.py createcachetable django_cache`.
- Usa `TRUST_LOCAL_PROXY=true` con la configuración Nginx de Biocom para reconocer HTTPS y aplicar los límites por IP del cliente.
- Ejecuta `python manage.py check --deploy` en el entorno de producción y revisa sus avisos antes de abrir el sitio.
- Define y ensaya restauración de base de datos y medios; revisa los textos institucionales de privacidad antes de anunciar el formulario.

## Verificación de salida

- Envía un mensaje de prueba a un buzón de verificación acordado y confirma tanto su recepción por correo como su registro en la bandeja del panel.
- Comprueba en móvil el formulario, la navegación y los enlaces principales antes de anunciar el dominio.
- Programa respaldos cifrados fuera del servidor y una verificación periódica; ensaya una restauración en una base aparte antes de depender del respaldo.
- La bandeja de contacto limita a ocho envíos válidos por IP en diez minutos y descarta silenciosamente los envíos que completan el campo trampa. En producción usa la caché de base de datos configurada arriba.

## Cuentas y rutas útiles

- Login: `/identity/`
- Admin: `/admin/`
- Registro: `/identity/register/`

## Respaldo y restauración

El comando `backup_lab` crea un ZIP con la base de datos, los archivos de `MEDIA_ROOT` y un manifiesto con tamaños y hashes SHA-256. Por defecto guarda el archivo en `../respaldos`, fuera del repositorio. También puedes indicar una carpeta segura fuera del proyecto:

```bash
python manage.py backup_lab --destino /ruta/segura/respaldos
python manage.py verificar_respaldo_laboratorio --archivo /ruta/segura/respaldos/biocom-FECHA.zip
```

La verificación no extrae ni restaura archivos. Comprueba el formato, las rutas y la integridad de cada archivo. El ZIP contiene datos del laboratorio y debe guardarse con acceso restringido. En SQLite se hace una copia consistente de la base activa; en PostgreSQL se exportan los registros con Django y se incluye la misma carpeta de medios.

### Restaurar una copia SQLite

1. Detén el servidor y conserva una copia de la base actual y de `MEDIA_ROOT` antes de continuar.
2. Verifica el ZIP con `verificar_respaldo_laboratorio`.
3. Extráelo en una carpeta temporal fuera del repositorio:

   ```bash
   python -m zipfile -e /ruta/segura/respaldos/biocom-FECHA.zip /tmp/biocom-restauracion
   ```

4. Comprueba la base extraída antes de reemplazar la actual:

   ```bash
   python -c "import sqlite3; db=sqlite3.connect('/tmp/biocom-restauracion/database/db.sqlite3'); print(db.execute('PRAGMA integrity_check').fetchone()[0]); db.close()"
   ```

   Continúa solo si imprime `ok`.
5. Aparta la base actual y la carpeta actual de medios con nombres de recuperación; copia en su lugar `database/db.sqlite3` y el contenido de `media/` del respaldo. Conserva las copias apartadas hasta confirmar que el sitio arrancó y las páginas cargan sus imágenes y archivos.
6. Ejecuta `python manage.py migrate` con la misma versión del proyecto y comprueba el sitio con `python manage.py check`.

### Restaurar una copia PostgreSQL

El miembro `database/django-fixture.json` es una exportación de registros, no una copia SQL del esquema. Restaura primero en una base PostgreSQL nueva y vacía con la misma versión del proyecto: configura temporalmente `DATABASE_URL` para apuntar a esa base, ejecuta `python manage.py migrate` y luego `python manage.py loaddata /tmp/biocom-restauracion/database/django-fixture.json`. Restaura también los archivos de `media/` en un `MEDIA_ROOT` vacío. Valida el sitio y cambia la configuración a la base restaurada solo después de comprobar los datos y archivos. Mantén la base y los medios anteriores hasta cerrar la revisión.

Si una restauración falla, detén el servidor y vuelve a colocar las copias apartadas de la base y los medios antes de arrancarlo. No extraigas un ZIP que no haya pasado la verificación.
