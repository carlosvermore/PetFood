# PetFood Android (`apps/mobile`)

App de cliente para Android escrita en **Kotlin 2.0.21 + Jetpack Compose (Material 3)**.
Se conecta por Wi-Fi local a la API que aloja **PetFood Hub** o la API en desarrollo; no usa
Internet ni pasarelas de pago (pagos en efectivo o transferencia).

- Paquete: `com.petfood.app` · versión `1.0.0` (versionCode 1)
- `minSdk = 26` (Android 8.0) · `targetSdk = 35` · `compileSdk = 35`
- Gradle 8.11.1 (wrapper incluido) · Android Gradle Plugin 8.7.3 · JDK 17

## Probar el APK ya compilado

El APK de la versión está en [`release/PetFood-1.0.0-android-debug.apk`](../../release/PetFood-1.0.0-android-debug.apk).

1. Copia el APK al teléfono y ábrelo; permite la instalación de orígenes desconocidos si Android lo
   solicita.
2. Asegúrate de que el PC y el teléfono están en la misma red Wi-Fi privada y de que PetFood Hub
   está en ejecución.
3. Abre **PetFood**, escribe la dirección LAN que muestra el escritorio (por ejemplo
   `http://192.168.1.20:8000`) y pulsa **«Conectar con mi tienda»**. La app acepta la URL con o sin
   `http://` y también sin el sufijo `/api/v1`.
4. La app **no escanea el código QR**: la dirección se escribe o se pega manualmente.

En el **emulador de Android** usa `http://10.0.2.2:8000` (dirección con la que el emulador accede
al `localhost` del PC).

## Instalar en un teléfono con ADB

```powershell
adb install -r release\PetFood-1.0.0-android-debug.apk
```

`adb` suele estar en `%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe`.

## Compilar desde el código fuente

Requisitos:

- **JDK 17** (`java -version`).
- **Android SDK** con la plataforma 35 y build-tools 35.0.0 (Android Studio o command line tools).
- Configura el SDK con `ANDROID_HOME` o creando `apps\mobile\local.properties` (archivo ignorado
  por Git):

  ```properties
  sdk.dir=C:/Users/TU_USUARIO/AppData/Local/Android/Sdk
  ```

Compilar y ejecutar las verificaciones:

```powershell
cd apps\mobile
.\gradlew.bat testDebugUnitTest lintDebug assembleDebug
```

- La primera vez, Gradle descarga su distribución y las dependencias (requiere Internet solo para
  compilar).
- El APK queda en `apps\mobile\app\build\outputs\apk\debug\app-debug.apk`; instálalo con
  `adb install -r apps\mobile\app\build\outputs\apk\debug\app-debug.apk` o cópialo al teléfono.

## Estructura

- `app/src/main/java/com/petfood/app/`: `MainActivity`, `AppViewModel`, cliente HTTP (`data/ApiClient.kt`),
  modelos, almacenamiento de sesión y pantallas Compose (`ui/`).
- `app/src/main/res/`: recursos, tema e icono.
- `app/src/test/`: pruebas unitarias JUnit 4 (formato de moneda, normalización de URL y máquina de
  estados).
- `gradlew.bat` / `gradlew`: Gradle Wrapper.

## Conexión y seguridad

- La app usa **HTTP local sin TLS** dentro de la LAN (configuración `network_security_config.xml` que
  permite tráfico sin cifrar solo para este escenario académico).
- Si no conecta: confirma que el servidor está en ejecución, que el puerto es el correcto, que el
  firewall de Windows permite el puerto en el perfil de red activo (Público o Privado) y que la
  Wi-Fi no tiene aislamiento de clientes (AP isolation). Prueba
  `http://<IP-LAN>:8000/api/v1/health` en el navegador del teléfono.
- Guía de red y firewall en el [README raíz](../../README.md#conectar-dispositivos-en-la-misma-wi-fi).
