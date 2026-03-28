# VoxFlow

Aplicación de escritorio para GNOME/Wayland orientada a dictado local y transcripción de voz utilizando modelos Whisper de alto rendimiento.

## 🚀 Nuevas Características (V0.2.0)

* **Interfaz Multisección**: Nuevo diseño centrado en navegación por pestañas (**Inicio, Modelos, Historial, Avanzado, Acerca de**).
* **Control de Hardware**: Selección dinámica de micrófonos físicos directamente desde la interfaz.
* **Optimización de Idioma**: Soporte para forzar idiomas específicos (Español configurado por defecto para mayor velocidad) o detección automática.
* **Gestión de Modelos**: Interfaz dedicada para visualizar el estado y tamaño de los modelos Whisper locales.
* **Historial Inteligente**: Registro persistente de transcripciones con capacidad de eliminación individual.
* **Privacidad Total**: Todo el procesamiento (audio y texto) ocurre 100% en tu máquina. Sin APIs externas.

## 🛠️ Desarrollo

El proyecto emplea de manera obligada el estándar definido con `uv` para gestionar el entorno y asegurar compatibilidad de manera ultrarrápida.

### Configuración del Entorno

Es necesario inicializar el entorno virtual con acceso a las librerías del sistema operativo (fundamental para GTK / `PyGObject`):

```bash
UV_CACHE_DIR=.uv-cache uv venv -c --system-site-packages -p python3 --no-python-downloads .venv
UV_CACHE_DIR=.uv-cache uv sync --group dev
```

### Ejecutar la aplicación

```bash
UV_CACHE_DIR=.uv-cache uv run voxflow
```

### Atajos y Automatización

Para invocar el inicio o detención manual de una grabación mediante línea de comandos (ideal para vincular a atajos de teclado de GNOME):

```bash
UV_CACHE_DIR=.uv-cache uv run voxflow --toggle-record
```

### Tests y Control de Calidad

```bash
UV_CACHE_DIR=.uv-cache uv run pytest tests/
```

---

## 🤖 Guías para Agentes de IA

Si un asistente de inteligencia artificial (agente de software) va a interactuar, contribuir, o codificar nuevas funciones sobre esta base, **DEBE de manera obligatoria** leer y seguir las reglas establecidas en: 

**👉 [AGENTS.md](.agents/AGENTS.md)**

Cualquier cambio propuesto debe alinearse con esos patrones de arquitectura, asincronía y convenciones de dependencias establecidos para mantener la estabilidad del proyecto.
