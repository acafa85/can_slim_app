# Guía y Proceso de Subida del Proyecto `can_slim_app`

Este documento detalla el procedimiento exacto de preparación, configuración y subida de todo el código del proyecto (backend y frontend integrados) a la cuenta de GitHub de **acafa85** bajo el repositorio **`can_slim_app`**.

Sirve como **instrucción de referencia** para que el modelo de IA o tú mismo puedan actualizar el código en el futuro de forma 100% automatizada y sin errores.

---

## 📌 1. Estructura General del Proyecto

El proyecto está estructurado de la siguiente manera:
- **`backend/`**: Servidor FastAPI con la lógica del negocio, escáner CAN SLIM, reportes PDF y analíticas de mercado.
- **`frontend/`**: Aplicación de React/Next.js con toda la interfaz de usuario moderna.
- **`src/`**, **`scripts/`**: Módulos utilitarios y pipelines de datos.
- **`subida/`**: Esta carpeta con la documentación del proceso de sincronización.

---

## ⚠️ 2. El Desafío del Submódulo y la Solución

### El problema:
La carpeta `frontend` contenía su propio archivo oculto `.git/`. Al subir el proyecto raíz, GitHub detecta `frontend` como un submódulo (gitlink). Si se sube así, la carpeta aparece gris y vacía en GitHub porque no tiene un archivo `.gitmodules` válido que configure su origen remoto de manera independiente.

### La solución aplicada:
1. **Remover el caché del gitlink**: Ejecutar `git rm --cached frontend` en la raíz para desenlazarla como submódulo.
2. **Respaldar el `.git` de frontend**: Renombrar la carpeta oculta `frontend/.git` a `frontend/.git_backup` para desactivar el repositorio interno sin perder su historial local.
3. **Agregar todo como un único repositorio**: Al hacer `git add .` desde la raíz, todos los archivos de `frontend` pasan a ser parte directa del repositorio principal `can_slim_app`.

---

## 🚀 3. Paso a Paso del Proceso de Subida

A continuación se detallan los comandos ejecutados para realizar la subida:

### Paso A: Inicialización y Estructura
```powershell
# 1. Asegurar archivo .gitignore correcto en la raíz para no subir entornos virtuales (.venv) ni caches
# (Creado con exclusiones para .venv, __pycache__, node_modules, etc.)
```

### Paso B: Integración del Frontend
```powershell
# 1. Desvincular el frontend como submódulo del índice de Git
git rm --cached frontend

# 2. Respaldar/Renombrar el .git interno del frontend
Rename-Item -Path "frontend\.git" -NewName ".git_backup" -Force

# 3. Añadir la documentación de subida
# (La carpeta 'subida' con este markdown)
```

### Paso C: Creación del Repositorio en GitHub
Se crea el repositorio remoto si no existe utilizando la API de GitHub o el navegador en la cuenta del usuario:
* **Nombre:** `can_slim_app`
* **Propietario:** `acafa85`
* **Visibilidad:** Privado o Público (según preferencia del usuario)

### Paso D: Configuración del Remoto y Push
```powershell
# 1. Cambiar el remote origin para que apunte al nuevo repositorio can_slim_app
git remote set-url origin https://github.com/acafa85/can_slim_app.git
# Si no existía origen: git remote add origin https://github.com/acafa85/can_slim_app.git

# 2. Añadir todos los archivos al commit
git add .

# 3. Crear el commit de inicio
git commit -m "Initial complete upload: backend, frontend, and upload documentation"

# 4. Forzar/Empujar las ramas a la rama principal (main)
git branch -M main
git push -u origin main --force
```

---

## 🔄 4. Cómo pedir futuras actualizaciones (Prompt de Instrucción)

Cuando realices cambios en el código y quieras que se suban automáticamente a tu cuenta de GitHub, solo copia y pega la siguiente instrucción en tu conversación con la IA:

> **PROMPT RECOMENDADO:**
> *"Hola. Por favor, actualiza mi código en GitHub en base a las instrucciones de la carpeta 'subida'. Sube todos los cambios realizados al repositorio `can_slim_app` en mi cuenta de acafa85."*

### Lo que la IA hará automáticamente al recibir ese prompt:
1. Identificar los archivos modificados tanto en `backend` como en `frontend`.
2. Ejecutar `git add .` para recopilar todas las modificaciones.
3. Crear un commit descriptivo sobre las mejoras implementadas (por ejemplo: `git commit -m "Update: optimized UI and charts integration"`).
4. Ejecutar `git push origin main` para sincronizar los cambios de forma inmediata.

---

*¡El proceso ya está completamente documentado y automatizado!*
