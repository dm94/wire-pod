# Guía de Integración: Vector + Hermes Agent

Esta guía explica cómo convertir tu robot Anki Vector en un compañero de IA más inteligente integrando `wire-pod` con [Hermes Agent de Nous Research](https://github.com/nousresearch/hermes-agent).

## Descripción General

`wire-pod` sirve como la interfaz de hardware de Vector (Voz, Animaciones, Cámara), mientras que `Hermes Agent` proporciona razonamiento avanzado, memoria y una personalidad personalizada.

La integración funciona ejecutando un "Bridge Adapter" (Adaptador de Puente) que hace que Hermes Agent parezca una API compatible con OpenAI para `wire-pod`.

## Requisitos Previos

1.  **wire-pod** instalado y funcionando en un servidor (Raspberry Pi, PC Linux o Docker).
2.  **Robot Vector** configurado para comunicarse con tu instancia de `wire-pod`.
3.  **Python 3.10+** instalado en el servidor que ejecutará Hermes Agent.

## Paso 1: Instalar Hermes Agent

Clona el repositorio de Hermes Agent e instala sus dependencias:

```bash
git clone https://github.com/nousresearch/hermes-agent.git
cd hermes-agent
./setup-hermes.sh
```

Asegúrate de tener tus claves de API de LLM (por ejemplo, OpenAI, OpenRouter o Anthropic) configuradas en tu entorno o mediante `hermes setup`.

## Paso 2: Configurar el puente Hermes-Vector

Copia los archivos `hermes_vector_bridge.py` y `vector_soul.md` de este proyecto al directorio raíz de `hermes-agent`.

Instala las dependencias del puente:
```bash
pip install fastapi uvicorn pydantic
```

Ejecuta el puente:
```bash
python hermes_vector_bridge.py
```
El puente comenzará a escuchar en `http://0.0.0.0:8000`.

## Paso 3: Configurar wire-pod

1.  Abre la interfaz web de `wire-pod` (usualmente `http://<tu-ip>:8080`).
2.  Navega a **Knowledge Graph**.
3.  Activa el Knowledge Graph si está desactivado.
4.  Configura los siguientes ajustes:
    *   **Provider**: `Custom`
    *   **Endpoint**: `http://<server-ip>:8000/v1`
    *   **Model**: `hermes`
    *   **API Key**: `any-value`
    *   **Enable Commands**: `Activado` (Requerido para animaciones)
5.  Haz clic en **Save**.

## Paso 4: Habla con Vector

Despierta a tu robot y hazle una pregunta:
> "Hey Vector, tengo una pregunta... ¿Quién eres?"

Vector ahora debería responder con la personalidad definida en `vector_soul.md` y usar animaciones como `thinking` o `happy`.

## Personalización

Puedes editar `vector_soul.md` para cambiar la personalidad de Vector, añadir más reglas o definir nuevos ejemplos. Hermes Agent recogerá estos cambios automáticamente cuando maneje una nueva solicitud.
